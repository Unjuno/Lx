#!/usr/bin/env python3
"""Reproduce a locked L1 migration locally. No Sites calls, uploads or credentials."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
COMPAT = ROOT / "recovery/library-compat"
LOCK = json.loads((HERE / "stage.lock.json").read_bytes())
FAKE = "appgprj_" + "0" * 32
HOSTING = (json.dumps({"project_id": FAKE, "capabilities": ["mcp"], "r2": "PROBE_LOG"},
                      indent=2) + "\n").encode()
MARKER = re.compile(rb'^const l1BuildRuntimeDigest = "([0-9a-f]{64})";\n')
ASSETS = ("recovered/v56/zip-head.bin", "recovered/v56/zip-tail.bin", "recovered/v43/fonts.bin",
          "recovered/v45/cpython-stdlib.bin", "recovered/v45/numpy-wheel.bin")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def files(path):
    """Depth-first order must match scripts/stamp-runtime.mjs."""
    check(path.is_dir() and not path.is_symlink(), f"not a directory: {path}")
    for item in sorted(path.iterdir()):
        check(not item.is_symlink(), f"unexpected link: {item}")
        if item.is_dir():
            yield from files(item)
        else:
            check(item.is_file(), f"not a file: {item}")
            yield item


class Digest:
    """Compute a normalized local tar footprint without creating an upload."""
    def __init__(self):
        self.digest = hashlib.sha256()
        self.size = 0

    def write(self, data):
        self.digest.update(data)
        self.size += len(data)
        return len(data)


def distribution(worker):
    """Check every byte, including the actual stamped index and local manifest."""
    source = worker / ".openai/hosting.json"
    check(not source.parent.is_symlink() and not source.is_symlink()
          and source.read_bytes() == HOSTING, "expected the offline placeholder manifest")
    runtime, sink = hashlib.sha256(), Digest()
    stamp = entry = None
    count = total = 0
    with tarfile.open(fileobj=sink, mode="w|", format=tarfile.USTAR_FORMAT) as tar:
        for file in files(worker / "dist"):
            name = file.relative_to(worker).as_posix()
            body = file.read_bytes()
            info = tarfile.TarInfo(name)
            info.size = len(body)
            tar.addfile(info, io.BytesIO(body))
            count += 1
            total += len(body)
            if name == "dist/.openai/hosting.json":
                check(body == HOSTING, "distribution manifest differs from source")
                continue
            check(name.startswith("dist/server/"), f"unexpected distribution path: {name}")
            rel = name[len("dist/server/"):]
            if rel == "index.js":
                marker = MARKER.match(body)
                check(marker, "missing runtime stamp")
                entry, stamp = sha(body), marker[1].decode()
                body = body[marker.end():]
            line = json.dumps([rel, sha(body)], separators=(",", ":"), ensure_ascii=False)
            runtime.update((line + "\n").encode())
    check((worker / "dist/.openai/hosting.json").is_file(), "missing deployment metadata")
    check(runtime.hexdigest() == stamp, "runtime bytes differ from stamp")
    return {"runtime": stamp, "entry_sha256": entry, "files": count, "bytes": total,
            "qa_tar_sha256": sink.digest.hexdigest(), "qa_tar_bytes": sink.size}


def inspect(worker, variant):
    result = distribution(worker)
    check(result == LOCK["builds"][variant], f"unrecognized {variant} distribution")
    return result


def assets(worker):
    # These are immutable storage inputs, not files to be added to the Worker.
    for name in ASSETS:
        file = worker / name
        check(file.resolve().is_relative_to(worker.resolve()) and not file.is_symlink()
              and file.is_file(), f"missing or linked fixture: {name}")
        data = file.read_bytes()
        check([len(data), sha(data)] == LOCK["assets"][name], f"fixture mismatch: {name}")


def fork(source, target):
    """Keep independent source and distribution copies; omit intermediate recovery trees."""
    target.mkdir()
    for name in ("dist", ".openai", "scripts", "vendor"):
        shutil.copytree(source / name, target / name)
    for path in source.glob("*.mjs"):
        shutil.copyfile(path, target / path.name)
    for name in ("ops-dashboard.html", "fixtures/l1-fixed-wasm.hex",
                 "fixtures/site-wasi/runtime-archive.json", "fixtures/site-wasi/site-wasi-runtime.mjs",
                 *ASSETS):
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, target / name)


def offline_checkout():
    def config(*args):
        result = subprocess.run(["git", "config", *args], cwd=ROOT, stdout=subprocess.PIPE)
        check(result.returncode in (0, 1), "could not verify checkout type")
        return result.stdout.strip()

    check(config("--bool", "--get", "core.sparseCheckout") != b"true", "sparse checkout refused")
    partial = r"^(extensions\.partialclone|remote\..*\.(promisor|partialclonefilter))$"
    check(not config("--name-only", "--get-regexp", partial), "partial clone refused")


def clean(commit):
    check(re.fullmatch("[0-9a-f]{40}", commit), "expected the full checked-out source SHA")
    offline_checkout()

    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=ROOT).decode().strip()
    check(git("rev-parse", "HEAD") == commit,
          "expected the full checked-out source SHA")
    check(Path(git("rev-parse", "--show-toplevel")).resolve() == ROOT
          and not git("status", "--porcelain", "--untracked-files=all"), "clean checkout required")


def verify_named(rows, runtime):
    env = rows[0]
    cases = [row for row in rows if row["kind"] == "case"]
    reads = [row for row in rows if row["kind"] == "full_readback"]
    check(env["kind"] == "environment" and env["scope"] == "local_worker_memory_storage_real_wasi"
          and env["runtime_build"] == runtime and env["wasm_sha256"] == LOCK["wasm_sha256"]
          and env["python_zip_sha256"] == LOCK["python_zip_sha256"], "wrong WASI environment")
    check(len(cases) == len({row["job_id"] for row in cases}) == LOCK["summary"]["cases"]
          and all(row["manifest"]["runtime_build"] == runtime and row["guest_starts"] == 1
                  for row in cases), "wrong or repeated named-output job")
    check(reads == [{"kind": "full_readback", "pass": True, "bytes": 1048576, "chunks": 128,
                     "hashes": [sha(bytes([n]) * 262144) for n in (1, 2, 3, 4)]}]
          and rows[-1] == LOCK["summary"], "named-output evidence differs")


def build(out, commit):
    clean(commit)
    check(not out.resolve().is_relative_to(ROOT), "use an external staging directory")
    out.mkdir(mode=0o700, parents=False, exist_ok=False)
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(out), GIT_NO_LAZY_FETCH="1",
               PYTHONDONTWRITEBYTECODE="1")

    def run(log, *args):
        with (out / log).open("xb") as stream:
            subprocess.run(args, cwd=ROOT, check=True, env=env, stdout=stream)

    base, bridge = out / "recovered-v68", out / "held-v68"
    named, candidate = out / "candidate-site", out / "held-named"
    run("restore.log", "bash", ROOT / "recovery/restore-v68.sh", FAKE, base, LOCK["suffix"])
    results = {base.name: inspect(base, base.name)}
    assets(base)
    for parent, child, patch in ((base, bridge, "queue-hold"), (base, named, "named-outputs"),
                                 (named, candidate, "queue-hold")):
        fork(parent, child)
        run(child.name + ".log", "bash", COMPAT / f"build-{patch}-candidate.sh", child)
        results[child.name] = inspect(child, child.name)
        assets(child)

    run("holds.jsonl", "node", COMPAT / "verify_queue_hold.mjs", bridge, candidate, base, named)
    check(sha((out / "holds.jsonl").read_bytes()) == LOCK["holds_sha256"], "hold regression differs")
    # Retire the external dispatch routes last. Neither queue-held predecessor is a release.
    overlay = COMPAT / "sites-only-worker"
    sites, final = out / "final-v68", out / "final-named"
    lightweight = {}
    for source, target in ((bridge, sites), (candidate, final)):
        run(target.name + ".log", "bash", overlay / "build.sh", source, target)
        results[target.name] = inspect(target, target.name)
        assets(target)
        log = target.name + "-lightweight.json"
        run(log, "node", ROOT / "recovery/v45/test-legacy.mjs",
            target / "dist/server", target / "recovered/v45")
        raw = (out / log).read_bytes()
        check(json.loads(raw) == LOCK["lightweight"], "lightweight WASI regression differs")
        lightweight[target.name] = {"runtime": results[target.name]["runtime"],
                                    "evidence_sha256": sha(raw)}
    run("retirement.log", "node", overlay / "test.mjs", sites, final)
    run("final-holds.jsonl", "node", COMPAT / "verify_queue_hold.mjs",
        sites, final, base, named, bridge, candidate)
    check(sha((out / "final-holds.jsonl").read_bytes()) == LOCK["final_holds_sha256"],
          "Sites-only hold regression differs")

    # Each executable gets fresh storage and its own proof; never inherit a predecessor's results.
    proofs = {}
    for worker in (candidate, final):
        log = worker.name + ".jsonl"
        # The verifier currently uses inline cases, but its CLI requires a second path.
        run(log, "node", "--expose-gc", COMPAT / "verify_named_outputs.mjs",
            worker, out / "cases.json")
        raw = (out / log).read_bytes()
        rows = [json.loads(line) for line in raw.splitlines()]
        verify_named(rows, results[worker.name]["runtime"])
        proofs[worker.name] = {"summary": rows[-1], "evidence_sha256": sha(raw)}
    clean(commit)
    report = {"scope": "offline_worker_memory_storage_real_wasi", "hosted_verified": False,
              "github_commit": commit, "builds": results, "named": proofs,
              "lightweight": lightweight, "immutable_assets": LOCK["assets"],
              "holds_sha256": LOCK["holds_sha256"], "final_holds_sha256": LOCK["final_holds_sha256"]}
    (out / "evidence.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="action")
    make = sub.add_parser("build", help="reconstruct all variants and test local WASI")
    make.add_argument("--commit", required=True)
    make.add_argument("out", type=Path, help="new, nonexistent directory outside the checkout")
    see = sub.add_parser("inspect", help="only verify a local Worker distribution, not its storage")
    see.add_argument("variant", choices=LOCK["builds"])
    see.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        check(LOCK["schema"] == 1, "unknown staging lock version")
        if args.action == "build":
            result = build(args.out.absolute(), args.commit)
        else:
            result = {"scope": "local_worker_only", "hosted_verified": False,
                      "distribution": inspect(args.directory, args.variant)}
    except (ValueError, OSError, subprocess.CalledProcessError, KeyError, IndexError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
