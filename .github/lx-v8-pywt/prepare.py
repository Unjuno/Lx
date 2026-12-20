"""Offline source admission and exact-pair check for the one-shot branch."""
import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import time

BRANCH = "refs/heads/lx-v8-recover-pywt-20261220"
MAIN = "98cffe2a60b07cf39cd17a24a11cbf88d947025e"
TREE = "aa7abba3aa147aecf88bed8045685cdc97ac988f"
BASE = "10e3626baec04f29a647710f78f2dac89e6c1bdd"
LOCK_SHA = "1a805f8c6d8d1d64ed0da592ebd2023f3e6544d5fd231c9f2675d06cb117c269"
PATCH_SHA = "9bfa341fee9c9f1f9bfb2720176a15df36d48477c5ad33cf5f72bf8ec8f49726"
STAGED_COLD_SHA = "6b1f7ff581246b698283f44150fa9011ced22201c189a4e9671ba4bb2c9d8ca4"
OPEN, CLOSE = 1797775223, 1797782400
CASE = Path("docs/lx-offline/native-cases/pywt-static")
TOOLS = Path(".github/lx-v8-pywt")
FILES = {".github/workflows/lx-v8-pywt-recovery.yml",
         str(TOOLS / "checkout-lock.json"), str(TOOLS / "recovery.patch"),
         str(TOOLS / "prepare.py")}
PINS = {
    "pywt-metered.wasm": ("d2b2648ab1f39810c8449485601982dc5426ed9e657f31ec87cc6ccf200f1c87", b"\0asm\x01\0\0\0"),
    "pywt-stdlib.zip": ("3bfc7dac242a8d96a9692f635e3bc1286164b7ce55900d61d1cd8da3c709bb83", b"PK\x03\x04"),
}

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def git(root, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1", GIT_TERMINAL_PROMPT="0",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="")
    return subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(root), *args],
                          check=True, capture_output=True, env=env, timeout=20).stdout

def revision(root, ref):
    return git(root, "rev-parse", "--verify", ref).decode("ascii").strip()

def changes(root, old, new):
    fields = git(root, "diff-tree", "--no-commit-id", "--name-status", "--no-renames",
                 "-r", "-z", old, new, "--").rstrip(b"\0").split(b"\0")
    need(len(fields) % 2 == 0, "unexpected Git change record")
    pairs = list(zip(fields[::2], fields[1::2]))
    return {name.decode("utf-8"): status.decode("ascii") for status, name in pairs}

def active_event(env, event):
    expectations = {"GITHUB_ACTIONS": "true", "RUNNER_ENVIRONMENT": "github-hosted",
                    "GITHUB_REPOSITORY": "Unjuno/Lx", "GITHUB_EVENT_NAME": "push",
                    "GITHUB_RUN_ATTEMPT": "1", "GITHUB_REF": BRANCH,
                    "GITHUB_JOB": "exact-recover-pair"}
    return (all(env.get(k) == v for k, v in expectations.items()) and
            event.get("ref") == BRANCH and event.get("before") == MAIN and
            event.get("after") == env.get("GITHUB_SHA") and
            len(env.get("GITHUB_SHA", "")) == 40 and
            event.get("created") is False and event.get("forced") is False and event.get("deleted") is False)

def is_clean(root):
    return not git(root, "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none")

def check_source(root, lock):
    need((lock["commit"], lock["tree"], lock["base"], lock["old_ci_tree"]) == (MAIN, TREE, BASE, TREE),
         "unexpected source lock")
    need(revision(root, "HEAD") == MAIN and revision(root, "HEAD^{tree}") == TREE and
         revision(root, "HEAD^") == BASE and is_clean(root), "checkout differs from certified source")
    items = {row["path"]: row for row in lock["fixed_files"]}
    expected = {name: {"added": "A", "modified": "M"}[row["action"]] for name, row in items.items()}
    need(len(items) == 19 and changes(root, BASE, MAIN) == expected, "fixed diff mismatch")
    paths = git(root, "ls-tree", "--full-tree", "-r", "-z", "HEAD", "--", *items)
    seen = set()
    for row in paths.rstrip(b"\0").split(b"\0"):
        mode_type_oid, name = row.split(b"\t", 1)
        name = name.decode("utf-8")
        mode, kind, oid = mode_type_oid.decode("ascii").split()
        item = items[name]
        p = root / name
        info = p.lstat()
        need(kind == "blob" and mode == item["mode"] == "100644" and oid == item["blob"] and
             p.resolve(strict=True) == p and stat.S_ISREG(info.st_mode) and not (info.st_mode & 0o111) and
             info.st_size == item["bytes"], "source file identity mismatch")
        data = p.read_bytes()
        need(len(data) == item["bytes"] and sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == oid,
             "source file bytes mismatch")
        seen.add(name)
    need(seen == set(items), "source checkout is incomplete")
    print(f"Exact certified source {MAIN} tree {TREE}; 19 changed blobs physically verified", flush=True)

OLD_GUARD = """    need(approved_environment(os.environ) and platform.machine() == "x86_64", "not the selected public CI attempt")
    pr = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
    need(pr["action"] == "labeled" and pr["label"]["name"] == LABEL and
         pr["pull_request"]["number"] == 206 and pr["pull_request"]["head"]["repo"]["full_name"] == "Unjuno/Lx",
         "not the same-repo explicit PyWavelets label")"""
NEW_GUARD = f"""    from importlib.util import module_from_spec, spec_from_file_location
    gate_path = Path(os.environ["RUNNER_TEMP"]) / "lx-v8-controls/prepare.py"
    gate_spec = spec_from_file_location("lx_v8_gate", gate_path)
    gate = module_from_spec(gate_spec)
    gate_spec.loader.exec_module(gate)
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
    need(args.recover_pair and platform.machine() == "x86_64" and
         gate.active_event(os.environ, event) and {OPEN} <= time.time() < {CLOSE},
         "not the dedicated same-repository recovery run")"""
OLD_END = "APPROVAL_END = 1797768000  # 2026-12-20 21:00 JST, PR #206 v5 only."
NEW_END = f"APPROVAL_END = {CLOSE}  # Recovery branch only: 2026-12-21 01:00 JST."

def recovery_variant(src):
    for old in (OLD_GUARD, OLD_END):
        need(src.count(old) == 1, "reviewed recovery context does not match")
    out = src.replace(OLD_GUARD, NEW_GUARD, 1).replace(OLD_END, NEW_END, 1)
    compile(out, "staged recovery driver", "exec")
    return out

def prepare(root):
    e = os.environ
    need(active_event(e, json.loads(Path(e["GITHUB_EVENT_PATH"]).read_bytes())), "wrong recovery event")
    need(OPEN <= time.time() <= CLOSE - 2520, "recovery time window exhausted")
    tip = e["GITHUB_SHA"]
    history = git(root, "rev-list", "--parents", "-n", "1", "HEAD").decode("ascii").split()
    need(history == [tip, MAIN] and is_clean(root) and
         changes(root, MAIN, tip) == {name: "A" for name in FILES}, "branch is not the isolated recovery diff")
    lock = (root / TOOLS / "checkout-lock.json").read_bytes()
    patch = (root / TOOLS / "recovery.patch").read_bytes()
    need(sha256(lock).hexdigest() == LOCK_SHA and sha256(patch).hexdigest() == PATCH_SHA,
         "checkout lock or exporter patch differs")
    controls = Path(e["RUNNER_TEMP"]) / "lx-v8-controls"
    controls.mkdir(mode=0o700)
    for name, data in {"prepare.py": Path(__file__).read_bytes(), "recovery.patch": patch}.items():
        with (controls / name).open("xb") as f:
            f.write(data)
    git(root, "checkout", "--detach", MAIN)
    check_source(root, json.loads(lock))
    git(root, "apply", "--check", str(controls / "recovery.patch"))
    git(root, "apply", str(controls / "recovery.patch"))
    staged = root / CASE / "cold_old1d_ci.py"
    src = staged.read_bytes()
    need(sha256(src).hexdigest() == STAGED_COLD_SHA, "reviewed recovery driver differs")
    staged.write_text(recovery_variant(src.decode("utf-8")), encoding="utf-8")

def check_pair(path, *, pins=PINS):
    need(path.resolve(strict=True) == path and set(os.listdir(path)) == set(pins),
         "requires exactly the two raw products")
    rows = []
    for name, (expected, magic) in pins.items():
        with os.fdopen(os.open(path / name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
            before = os.fstat(stream.fileno())
            need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and 0 < before.st_size < 32 * 1024**2,
                 "raw product is not a bounded regular file")
            header = stream.read(len(magic))
            need(header == magic, "raw product magic")
            remaining, h = before.st_size - len(header), sha256(header)
            while remaining:
                raw = stream.read(min(1 << 20, remaining))
                need(bool(raw), "raw product became truncated")
                h.update(raw)
                remaining -= len(raw)
            after = os.fstat(stream.fileno())
            current = (path / name).lstat()
            fingerprint = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
            need(not stream.read(1) and fingerprint(before) == fingerprint(after) == fingerprint(current) and
                 h.hexdigest() == expected, "raw product identity differs from certified run")
            rows.append({"name": name, "bytes": before.st_size, "sha256": expected})
    need(set(os.listdir(path)) == set(pins), "unexpected additional output")
    return rows

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("prepare", "verify-pair"))
    p.add_argument("directory", type=Path)
    args = p.parse_args()
    if args.mode == "prepare":
        prepare(args.directory.resolve(strict=True))
    else:
        print(json.dumps(check_pair(args.directory), sort_keys=True), flush=True)

if __name__ == "__main__":
    main()
