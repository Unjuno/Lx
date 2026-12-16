"""One-shot offline h5netcdf + Pyfive assay. Default: inspect only, no Wasm compilation or guest."""
import argparse
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import time

ROOT = Path(__file__).resolve().parent
TAR = "ed91adfd37beb88864d5f6864959e85c33d423a8b3f1378bbbdddf2d86eada2f"
PINS = {
    "python315-metered.wasm": "fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096",
    "python315.zip": "ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db",
    "site-wasi-runtime.mjs": "d000e0e974afead7125cbe76add16d98d147260ebcd7d2fd5c8b19a30ee4dbe9",
    "project.zip": "3930e512c8a5371682e0f80e4fc415147dffda2022c3d67a3f3d304be3d2f17c",
    "dependencies.zip": "125b1319178f2d6ea41b262fb2100875667212418353de7308be99b065353292",
    "probe.py": "de590460a1ad5fec067eaaa4367bb5d27c16faf80b7774a820c49ad881525ed4",
    "oracle.py": "29070e7f4acb3df62155651f16df6ab8a712bbd13f7510b1703d8d8dc6365422",
    "fixtures.zlib-b64.json": "36a0aac73d13951861d83ec57c4931c78db73559f9128b5b202e9f1fb36e1336",
}
SHIM_META = "4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c"
SHIM_INV = "699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9"
SHIM_DIST = (
    "debug.js", "fd.js", "fs_mem.js", "fs_opfs.js", "index.js",
    "strace.js", "tsconfig.tsbuildinfo", "wasi.js", "wasi_defs.js",
)
NODE = """
import {readFileSync as read} from 'node:fs';
import {createWasiRunner} from './site-wasi-runtime.mjs';
const run = createWasiRunner(new WebAssembly.Module(read('python315-metered.wasm')), read('python315.zip'));
const result = run(read('probe.py', 'utf8'), {
    projectFiles: ['project.zip', 'dependencies.zip'].map(name => ({name, data: read(name)})), fuel: 650000000
});
process.stdout.write(JSON.stringify(result));
"""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def static_check(wasm):
    s = io.BytesIO(wasm)

    def leb():
        value = 0
        for shift in (0, 7, 14, 21, 28):
            b = s.read(1)[0]
            value |= (b & 127) << shift
            if b < 128:
                return value
        raise ValueError("bad LEB")

    require(s.read(8) == b"\0asm\1\0\0\0", "bad WASM header")
    names, imports, memory = {}, 0, None
    while ident := s.read(1):
        n = leb()
        end = s.tell() + n
        if ident == b"\2":
            for _ in range(leb()):
                require(s.read(leb()) == b"wasi_snapshot_preview1", "non-WASI import")
                s.read(leb())
                require(leb() == 0, "non-function")
                leb()
                imports += 1
        elif ident == b"\5":
            memory = [leb(), leb(), leb(), leb()]
        elif ident == b"\7":
            for _ in range(leb()):
                name = s.read(leb()).decode()
                names[name] = leb()
                leb()
        s.seek(end)
    require(memory == [1, 1, 640, 1536] and imports == 42, "memory/import gate")
    require([names[n] for n in ["_start", "memory", "__l1_remaining"]] == [0, 2, 3], "exports")


def read_local(path, cap):
    require(not path.is_symlink() and path.is_file(), f"missing or unsafe file: {path}")
    with path.open("rb") as stream:
        data = stream.read(cap + 1)
    require(len(data) <= cap, f"too large: {path}")
    return data


def project_inputs(project, dependencies):
    content = {f: read_local(ROOT / f, 16384) for f in ("probe.py", "oracle.py", "fixtures.zlib-b64.json")}
    content["project.zip"] = read_local(project, 262144)
    content["dependencies.zip"] = read_local(dependencies, 262144)
    return content


def stage(archive, project, dependencies):
    require(sha256(archive.read_bytes()).hexdigest() == TAR, "wrong v35 archive")
    content = project_inputs(project, dependencies)
    shim = ["shim/package.json"] + ["shim/dist/" + f + ".js" for f in
            ("strace", "fs_opfs", "fs_mem", "fd", "wasi", "index", "debug", "wasi_defs")]
    with tarfile.open(archive) as tar:
        for name in ["python315-metered.wasm", "stdlib.bin", "site-wasi-runtime.mjs", *shim]:
            content[name] = tar.extractfile("dist/server/wasi/" + name).read()
    content["python315.zip"] = gzip.decompress(content.pop("stdlib.bin"))
    return check_content(content)


def stage_runtime(runtime, project, dependencies):
    content = project_inputs(project, dependencies)
    runtime_names = {
        "python315-metered.wasm": ("ode.wasm", 27543386),
        "python315.zip": ("ode.zip", 15114028),
        "site-wasi-runtime.mjs": ("loader.mjs", 5033),
    }
    for name, (src, cap) in runtime_names.items():
        content[name] = read_local(runtime / src, cap)
    content["shim/package.json"] = read_local(runtime / "shim/package.json", 1373)
    require(sha256(content["shim/package.json"]).hexdigest() == SHIM_META, "wrong shim package metadata")
    inventory = []
    for name in SHIM_DIST:
        part = "shim/dist/" + name
        content[part] = read_local(runtime / part, 65536)
        inventory.append([name, sha256(content[part]).hexdigest()])
    digest = sha256(json.dumps(inventory, separators=(",", ":")).encode()).hexdigest()
    require(digest == SHIM_INV, "wrong shim distribution inventory")
    return check_content(content)


def check_content(content):
    for name, digest in PINS.items():
        require(sha256(content[name]).hexdigest() == digest, "wrong " + name)
    require(len(content["probe.py"]) <= 16384 and max(len(content[k]) for k in ("project.zip", "dependencies.zip")) <= 262144, "project size")
    require(max(len(content[k]) for k in ("python315-metered.wasm", "python315.zip")) <= 32 << 20, "ABI size")
    static_check(content["python315-metered.wasm"])
    return content


def journal(path, data):
    with path.open("x") as stream:
        json.dump(dict(data, utc=datetime.now(timezone.utc).isoformat()), stream, sort_keys=True, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", nargs="?", type=Path, help="exact v35 archive for the legacy route")
    parser.add_argument("--runtime", type=Path, help="directory from recover_v38.py --profile meshio")
    parser.add_argument("--project-zip", type=Path, default=ROOT / "project.zip")
    parser.add_argument("--dependencies-zip", type=Path, default=ROOT / "dependencies.zip")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--journal", type=Path, help="new durable directory for one approved run")
    args = parser.parse_args()
    if (args.archive is None) == (args.runtime is None):
        parser.error("provide the legacy archive or --runtime, not both")
    if args.run != (args.journal is not None):
        parser.error("--run requires --journal and vice versa")
    if args.runtime is not None:
        content = stage_runtime(args.runtime, args.project_zip, args.dependencies_zip)
    else:
        content = stage(args.archive, args.project_zip, args.dependencies_zip)
    report = dict(scope="offline-h5netcdf-pyfive-calibration", sha256=PINS, archive=TAR if args.archive else None,
                  input_mode="pinned-recovery-directory" if args.runtime else "pinned-v35-tar",
                  runner=sha256(Path(__file__).read_bytes()).hexdigest(),
                  fuel_cap=650000000, max_memory_mib=96, initial_memory_mib=40,
                  stdout_cap=4000, stderr_cap=2000)
    if not args.run:
        print(json.dumps(dict(report, state="preflight", instances=0), sort_keys=True))
        return
    require(not args.journal.exists() and not args.journal.is_symlink(), "prior journal; do not rerun")
    require(subprocess.run(["node", "--version"], capture_output=True, text=True,
                           timeout=5, check=True).stdout.strip() == "v24.24.0", "wrong Node version")
    args.journal.mkdir()
    start, end = args.journal / "started.json", args.journal / "terminal.json"
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name, blob in content.items():
            path = work / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(blob)
        journal(start, dict(report, state="pending_or_started"))
        stamp = time.monotonic()
        p = subprocess.run(["node", "--input-type=module", "-"], input=NODE, text=True,
                           cwd=work, capture_output=True, timeout=90, check=True)
        elapsed = time.monotonic() - stamp
        result = json.loads(p.stdout)
        passed = (result["exit_code"] == 0 and result["termination"] is None and
                  not result["stderr"] and not p.stderr and 0 < result["fuel_used"] <= report["fuel_cap"]
                  and len(result["stdout"].encode()) <= report["stdout_cap"])
        audit = None
        if passed:
            q = subprocess.run(["python3", "-IB", "oracle.py"], cwd=work, capture_output=True,
                               input=result["stdout"], text=True)
            passed = q.returncode == 0
            audit = json.loads(q.stdout) if passed else q.stderr[-1200:]
        receipt = dict(report, state="terminal", instances=1, **result, elapsed_s=elapsed,
                       oracle=audit, verified=passed, started_sha256=sha256(start.read_bytes()).hexdigest())
        journal(end, receipt)
        print(json.dumps(receipt, sort_keys=True))
        require(passed, "guest or oracle unsuccessful; inspect terminal.json")


if __name__ == "__main__":
    main()
