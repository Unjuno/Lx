"""Verify inputs by default. A reconciled, fresh run ends before any link."""
import argparse
from collections import defaultdict
import json
import os
import re
import resource
import shlex
import shutil
import signal
import subprocess
import time
import hashlib
from pathlib import Path
PY = "Python-3.15.2"
SDK = "tools/wasi-sdk-34.0-x86_64-linux"
HOST = "tools/python/bin/python3.15"
NP_INC = "numpy-install/usr/local/lib/python3.15/site-packages/numpy/_core/include"
PXDS = "numpy-build/numpy"
CY = "tools/pylib/Cython"
CONFIG = PY + "/cross-build/wasm32-wasip1"
SYS = SDK + "/share/wasi-sysroot"
NM = SDK + "/bin/llvm-nm"
CC = SDK + "/bin/clang++"
LAUNCH = "tools/pylib/cython.py"
FILES = [HOST, "tools/python/lib/libpython3.15.so.1.0", LAUNCH, CC, NM,
         SDK + "/lib/libLLVM.so", SDK + "/lib/libclang-cpp.so", CONFIG + "/pyconfig.h"]
TREES = [CY, PY + "/Include", NP_INC, PXDS, SYS + "/include", SDK + "/lib/clang/23/include"]


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_digest(root, sub):
    h = hashlib.sha256()
    for p in sorted((root / sub).rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        if sub == PXDS and p.suffix not in (".pxd", ".pxi"):
            continue
        if not p.resolve().is_relative_to(root):
            raise ValueError("dependency escapes toolchain tree")
        h.update(p.relative_to(root).as_posix().encode() + b"\0" + digest(p).encode() + b"\n")
    return h.hexdigest()

MANIFEST = "4ffd23648ae7b6dd583e9b250347494dd4d3a714f93a68fe3993ea95063cc318"
MODULES = ("base", "convert", "dispatch")
DATA = "qutip/core/data"
LIMIT = 8 << 20


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_pins():
    path = Path(__file__).with_name("inputs.json")
    require(digest(path) == MANIFEST, "unexpected input manifest")
    return json.loads(path.read_bytes())


def verify(toolchain, source, pins):
    for name in FILES + TREES:
        p = toolchain / name
        require(p.resolve(strict=True).is_relative_to(toolchain), "external toolchain path")
        observed = digest(p) if name in FILES else tree_digest(toolchain, name)
        require(observed == pins["toolchain"][name], f"toolchain mismatch: {name}")
    snapshot = {}
    for name, pin in pins["sources"].items():
        p = source / name
        require(p.resolve(strict=True).is_relative_to(source), "external source")
        require(p.stat().st_size == pin["bytes"], f"wrong size: {name}")
        content = p.read_bytes()
        blob = hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()
        require(hashlib.sha256(content).hexdigest() == pin["sha256"] and blob == pin["git_blob"],
                f"wrong upstream content: {name}")
        snapshot[name] = content
    return snapshot


def sections(data):
    def leb(pos, end):
        result = 0
        for shift in range(0, 35, 7):
            require(pos < end, "truncated LEB")
            byte = data[pos]
            pos += 1
            result |= (byte & 127) << shift
            if not byte & 128:
                require(result <= 0xffffffff, "bad LEB")
                return result, pos
        raise ValueError("bad LEB")

    require(data.startswith(b"\0asm\x01\0\0\0"), "not wasm v1")
    pos, names = 8, set()
    while pos < len(data):
        kind = data[pos]
        n, pos = leb(pos + 1, len(data))
        end = pos + n
        require(end <= len(data), "truncated section")
        if kind == 0:
            n, start = leb(pos, end)
            require(start + n <= end, "truncated custom name")
            names.add(data[start:start+n].decode("utf-8"))
        pos = end
    require({"linking", "reloc.CODE"} <= names, "not a relocatable code object")
    return sorted(names)


def strong_check(outputs):
    require(set(outputs) == set(MODULES), "incomplete module group")
    owners, kinds = defaultdict(list), {}
    for m in MODULES:
        init = []
        kinds[m] = []
        for row in outputs[m].splitlines():
            fields = row.split()
            require(len(fields) == 4, "unknown nm row")
            symbol, kind, addr, size = fields
            require(len(kind) == 1 and kind in "ABDGIRSTNUvwVWCu" and
                    all(re.fullmatch("[a-fA-F0-9]+", x) for x in (addr, size)), "unknown nm type/value")
            if symbol == "_idxint_size":
                kinds[m].append(kind)
            if kind not in "UvwVWCu":  # undefined, weak, common, GNU unique
                owners[symbol].append(m)
                if symbol.startswith("PyInit_"):
                    init.append((symbol, kind))
        require(init == [("PyInit_" + m, "T")], f"invalid initializer: {m}")
    duplicates = {k: v for k, v in sorted(owners.items()) if len(v) > 1}
    return {"strong_duplicates": duplicates, "_idxint_size": kinds,
            "status": "strong_collision" if duplicates else "objects_scanned"}


def deps(job, depfile, artifact, roots, mandatory):
    text = depfile.read_text().replace("\\\n", " ")
    target, _, inputs = text.partition(":")
    require(target == artifact, f"wrong depfile target: {target}")
    identities = {}
    for name in shlex.split(inputs):
        path = (job / name).resolve(strict=True)
        require(any(path == r or r.is_dir() and path.is_relative_to(r) for r in roots),
                f"unapproved input: {path.name}")
        identities[os.path.relpath(path, job)] = digest(path)
    require(all(os.path.relpath(f, job) in identities for f in mandatory),
            f"missing dependency in {depfile.name}")
    return identities


def record(path, data):
    with path.open("x") as f:
        json.dump(data, f, sort_keys=True, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    sync_directory(path.parent)


def sync_directory(directory):
    fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def check_clearance(ledger, pins):
    # A remote, reconciled ledger is mandatory; a lost local workspace is NOT clearance.
    expected = {"status": "cleared_for_new_compact_session", "manifest_sha256": MANIFEST,
                "terminal_objects": pins["receipts"], "active": [], "unresolved": []}
    def unique(pairs):
        require(len(dict(pairs)) == len(pairs), "duplicate key in clearance")
        return dict(pairs)
    require(json.loads((ledger / "clearance.json").read_bytes(), object_pairs_hook=unique) == expected,
            "uncleared, active or unresolved attempt")
    require(not (ledger / "compact-session").exists(), "existing session: never replay")
    require({p.name for p in ledger.iterdir()} == {"clearance.json"}, "unclear ledger contents")


def run(cmd, state, job, env, step, timeout):
    def limits():
        resource.setrlimit(resource.RLIMIT_FSIZE, (LIMIT, LIMIT))
    start = time.monotonic()
    with (job / (step + ".out")).open("xb") as out, (job / (step + ".err")).open("xb") as err:
        proc = subprocess.Popen(cmd, cwd=job, env=env, stdout=out, stderr=err, stdin=subprocess.DEVNULL,
                                start_new_session=True, preexec_fn=limits)
        try:
            code = proc.wait(timeout=timeout)
        except BaseException:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            raise
    state["steps"][step] = {"exit": code, "elapsed_s": round(time.monotonic() - start, 3)}
    require(code == 0, f"{step} failed: {code}")
    if step.endswith(".nm"):
        require(not (job / (step + ".err")).stat().st_size, "nm diagnostics")
        return (job / (step + ".out")).read_text()


def session(toolchain, snapshot, ledger, pins):
    check_clearance(ledger, pins)
    require(shutil.disk_usage(ledger).free >= 128 << 20, "need 128 MiB free")
    job = ledger / "compact-session"
    job.mkdir(mode=0o700)  # O_EXCL equivalent: a racing or interrupted session blocks replay.
    sync_directory(ledger)
    record(job / "started.json", {"manifest_sha256": MANIFEST, "utc_ns": time.time_ns(),
                                  "recipe_sha256": digest(Path(__file__)),
                                  "clearance_sha256": digest(ledger / "clearance.json")})
    state = {"status": "interrupted_or_failed", "steps": {}, "objects": {},
             "scope": "three direct objects only; no link, guest, import, Qobj or Sites"}
    try:
        src = job / "upstream"
        for name, data in snapshot.items():
            dst = src / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
        env = {"LC_ALL": "C", "HOME": str(job), "TMPDIR": str(job), "PATH": "/usr/bin:/bin",
               "PYTHONPATH": str(toolchain / "tools/pylib"), "PYTHONHASHSEED": "0"}
        cyroots = [src, toolchain / CY, toolchain / PXDS]
        inc = [toolchain / (PY + "/Include"), toolchain / CONFIG, toolchain / NP_INC, src / DATA]
        pyconfig = inc[1] / "pyconfig.h"
        headers = [inc[0], pyconfig, inc[2], inc[3], toolchain / (SYS + "/include"),
                   toolchain / (SDK + "/lib/clang/23/include")]
        symbols = {}
        for m in MODULES:
            cpp, obj = m + ".cpp", m + ".o"
            pyx = Path("upstream") / DATA / (m + ".pyx")
            run([toolchain / HOST, "-sSB", toolchain / LAUNCH, "--cplus", "--module-name",
                 "qutip.core.data." + m, "--depfile", "-I", "upstream", "-I", toolchain / "numpy-build",
                 "-o", cpp, pyx], state, job, env, m + ".cython", 45)
            cy = deps(job, job / (cpp + ".dep"), cpp, cyroots, [job / pyx, src / DATA / "base.pxd"])
            run([toolchain / CC, "--no-default-config", "-ffp-contract=off", "--target=wasm32-wasip1",
                 "--sysroot=" + str(toolchain / SYS), "-fwasm-exceptions", "-O2",
                 *["-I" + str(i) for i in inc], "-MD", "-MF", m + ".headers.d", "-c", cpp, "-o", obj],
                state, job, env, m + ".clang", 45)
            hdr = deps(job, job / (m + ".headers.d"), obj, headers + [job / cpp],
                       [job / cpp, inc[0] / "Python.h", pyconfig, inc[3] / "src/intdtype.h"])
            record(job / (m + ".inputs.json"), {"cython": cy, "headers": hdr})
            path = job / obj
            state["objects"][m] = {"path": obj, "sha256": digest(path), "bytes": path.stat().st_size,
                                   "sections": sections(path.read_bytes()), "cpp_sha256": digest(job / cpp)}
            symbols[m] = run([toolchain / NM, "-P", "--extern-only", "--no-demangle", obj],
                             state, job, env, m + ".nm", 5)
        for m, entry in state["objects"].items():
            require(digest(job / entry["path"]) == entry["sha256"], f"object changed: {m}")
        require(verify(toolchain, src, pins) == snapshot, "inputs changed")
        state.update(strong_check(symbols))
        return state
    except BaseException as exc:
        state["error_type"] = type(exc).__name__
        raise
    finally:
        state["utc_ns"] = time.time_ns()
        record(job / "terminal.json", state)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("toolchain", type=Path)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--execute-fresh", type=Path, metavar="DURABLE_LEDGER",
                        help="one new reconciled session only, see README")
    args = parser.parse_args()
    pins = read_pins()
    root = args.toolchain.resolve(strict=True)
    snapshot = verify(root, args.upstream.resolve(strict=True), pins)
    if args.execute_fresh is None:
        print(json.dumps({"status": "inputs_verified_only", "sources": len(snapshot),
                          "toolchain_pins": len(pins["toolchain"]), "manifest_sha256": MANIFEST}))
        return 0
    report = session(root, snapshot, args.execute_fresh.resolve(strict=True), pins)
    print(json.dumps(report, sort_keys=True))
    return 1 if report["strong_duplicates"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
