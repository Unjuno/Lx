#!/usr/bin/env python3
"""Dispatch bounded, named LX WASIp1 recipe entrypoints without a shell.

This is an offline build-host tool; it does not activate a Site, link an
unverified module, or turn source/compile evidence into a runtime result.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

SCHEMA = "lx.portable-recipe/v1"
ID = re.compile(r"[a-z0-9][a-z0-9-]{0,79}\Z")
REL = re.compile(r"[A-Za-z0-9_.+-]+\Z")
HEX = {40, 64, 128}
STAGES = {"source-preflight", "compile-only"}
ROOT = Path(__file__).resolve().parent


def fail(message):
    raise ValueError(message)


def read_json(path):
    if path.is_symlink() or not path.is_file():
        fail("missing regular recipe manifest")
    if path.stat().st_size > 1024 * 1024:
        fail("recipe manifest exceeds size limit")
    return json.loads(path.read_text(encoding="utf-8"))


def package_dir(root, recipe_id):
    if not ID.fullmatch(recipe_id):
        fail("invalid recipe identifier")
    path = root / recipe_id
    if path.is_symlink() or not path.is_dir() or path.resolve().parent != root.resolve():
        fail("missing or unsafe package directory")
    return path


def entrypoint(folder, name):
    if not isinstance(name, str):
        fail("entrypoint must be a relative Python path")
    parts = name.split("/")
    if not all(REL.fullmatch(p) and p not in (".", "..") for p in parts):
        fail("unsafe recipe entrypoint")
    if not name.endswith(".py"):
        fail("entrypoint must be a Python script")
    path = folder
    for part in parts:
        path = path / part
        if path.is_symlink():
            fail("symlink entrypoint is not allowed")
    if not path.is_file() or not path.resolve().is_relative_to(folder.resolve()):
        fail("missing or unsafe recipe entrypoint")
    return path


def has_exact_pin(value):
    if isinstance(value, dict):
        return any(has_exact_pin(v) for v in value.values())
    if isinstance(value, list):
        return any(has_exact_pin(v) for v in value)
    return isinstance(value, str) and len(value) in HEX and bool(re.fullmatch(r"[0-9a-f]+", value))


def validate_manifest(folder, data):
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        fail("unknown portable recipe schema")
    if data.get("id") != folder.name or not ID.fullmatch(folder.name):
        fail("recipe identifier differs from directory")
    if data.get("target") != "wasm32-wasip1":
        fail("recipe target must be wasm32-wasip1")
    if data.get("stage") not in STAGES:
        fail("stage must state source-preflight or compile-only")
    names = data.get("entrypoints")
    if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
        fail("at least one named entrypoint is required")
    if len(names) != len(set(names)):
        fail("duplicate entrypoint")
    for name in names:
        entrypoint(folder, name)
    inputs = data.get("publicInputs")
    if not isinstance(inputs, list) or not inputs or not all(has_exact_pin(x) for x in inputs):
        fail("each public input must carry an exact SHA or commit pin")
    private = data.get("privatePrerequisites")
    if not isinstance(private, list):
        fail("privatePrerequisites must be a list of named roles")
    # The package manifest may describe the role, but cannot publish its
    # private custody location or identity. A CLI --input supplied by the
    # operator is the only location for these bytes.
    for x in private:
        if not isinstance(x, (str, dict)):
            fail("invalid private prerequisite")
        encoded = json.dumps(x, ensure_ascii=False)
        if re.search(r'"(?:/|[A-Za-z]:[\\\\/])', encoded) or re.search(
                r"\b(?:libfile|file)_[A-Za-z0-9_-]{12,}\b", encoded):
            fail("private custody location or identity in recipe")
    serialized = json.dumps(data, ensure_ascii=False)
    if re.search(r"\b(?:libfile|file)_[A-Za-z0-9_-]{12,}\b", serialized) or any(
            m in serialized for m in ("BEGIN PRIVATE KEY", "Authorization:",
                                      "OPENAI_API_KEY", "AWS_SECRET_ACCESS_KEY")):
        fail("private custody or credential marker in public recipe")
    evidence = data.get("evidence")
    if not isinstance(evidence, (dict, str)) or not evidence:
        fail("recipe must state evidence boundary")
    # The common recipe cannot authorize active Site delivery or guest runs.
    if data.get("siteActivation") is True or data.get("runnable") is True:
        fail("candidate recipe cannot claim Site activation or full runtime readiness")
    return data


def load_recipe(root, recipe_id):
    folder = package_dir(root, recipe_id)
    data = validate_manifest(folder, read_json(folder / "recipe.json"))
    return folder, data


def recipe_ids(root):
    return sorted(p.name for p in root.iterdir()
                  if p.is_dir() and not p.is_symlink()
                  and ID.fullmatch(p.name) and (p / "recipe.json").is_file())


def test_command(folder):
    return [sys.executable, "-IB", "-m", "unittest", "discover",
            "-s", str(folder), "-p", "test_*.py", "-v"]


def run(argv=None, *, root=ROOT, runner=subprocess.run):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("list", help="list checked recipe metadata, no build")
    check = sub.add_parser("check", help="validate one or all manifests")
    check.add_argument("recipe", nargs="?", default="all")
    test = sub.add_parser("test", help="run deterministic local package tests")
    test.add_argument("recipe", nargs="?", default="all")
    call = sub.add_parser("run", help="explicitly invoke one named recipe entrypoint")
    call.add_argument("recipe")
    call.add_argument("entrypoint")
    call.add_argument("args", nargs=argparse.REMAINDER)
    a = parser.parse_args(argv)
    try:
        if a.action == "run":
            folder, data = load_recipe(root, a.recipe)
            if a.entrypoint not in data["entrypoints"]:
                fail("entrypoint not listed in exact recipe")
            path = entrypoint(folder, a.entrypoint)
            args = a.args[1:] if a.args[:1] == ["--"] else a.args
            return runner([sys.executable, "-IB", str(path), *args], cwd=folder,
                          check=False).returncode
        ids = recipe_ids(root) if a.action == "list" or a.recipe == "all" else [a.recipe]
        if not ids:
            fail("no portable recipes found")
        checked = [(folder, data) for folder, data in (load_recipe(root, rid) for rid in ids)]
        if a.action == "test":
            for folder, data in checked:
                if not list(folder.glob("test_*.py")):
                    fail("recipe tests missing: " + data["id"])
                result = runner(test_command(folder), cwd=folder, check=False)
                if result.returncode:
                    return result.returncode
        print(json.dumps([{"id": data["id"], "target": data["target"],
                           "stage": data["stage"], "entrypoints": data["entrypoints"]}
                          for _, data in checked], sort_keys=True))
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print("LX portable recipe HOLD: " + str(e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(run())
