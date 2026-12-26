#!/usr/bin/env python3
"""Portable, offline Arrow 20.0.0/PyArrow selected WASIp1 recipe.

The recipe deliberately does not claim a complete Arrow package or a guest pass.
No downloads, linking, native execution, installation, or Site publication.
"""
import argparse
import ctypes
import io
import resource
import time
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tarfile
import zipfile

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / "inputs.lock.json").read_text(encoding="utf-8"))

def checked(condition, message):
    if not condition:
        raise ValueError(message)

def relative_name(name):
    checked(isinstance(name, str) and name and "\\" not in name and
            not name.startswith("/") and ":" not in name, "unsafe relative path")
    p = PurePosixPath(name)
    checked(all(x not in ("", ".", "..") for x in name.split("/")) and
            p.as_posix() == name, "unsafe relative path: " + name)
    return p

def root_path(value):
    p = Path(value).resolve(strict=True)
    checked(p.is_dir(), "expected directory")
    return p

def named_file(root, name):
    p = root.joinpath(*relative_name(name).parts)
    checked(p.resolve(strict=True) == p and p.is_file() and not p.is_symlink(),
            "non-regular or redirected input: " + name)
    return p

def file_pin(path):
    h = hashlib.sha256()
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    try:
        before = os.fstat(fd)
        checked(stat.S_ISREG(before.st_mode), "not a regular input")
        count = 0
        with os.fdopen(os.dup(fd), "rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                h.update(block)
                count += len(block)
        after = os.fstat(fd)
        checked((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns,
                 before.st_ctime_ns) ==
                (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns,
                 after.st_ctime_ns) and count == before.st_size,
                "input changed during read")
        return [count, h.hexdigest()]
    finally:
        os.close(fd)

def verify_file(root, name, pin):
    p = named_file(root, name)
    checked(file_pin(p) == pin, "input pin mismatch: " + name)
    return p

def verify_rows(root, rows):
    for row in rows:
        verify_file(root, row[0], row[1])
    return len(rows)

def new_root(value):
    p = Path(value)
    parent = p.parent.resolve(strict=True)
    p = parent / p.name
    checked(not p.exists() and not p.is_symlink(), "output already exists")
    p.mkdir(mode=0o700)
    return p

def write_json(path, data):
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")

def exact_archive(path, role):
    matches = [x for x in LOCK["archives"] if x["id"] == role]
    checked(len(matches) == 1, "unknown archive role")
    a = matches[0]
    p = Path(path).resolve(strict=True)
    checked(file_pin(p) == [a["size"], a["sha256"]], "archive pin mismatch: " + role)
    return p

def copy_verified(src, dest, pin):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with src.open("rb") as f, dest.open("xb") as out:
        shutil.copyfileobj(f, out)
    checked(file_pin(dest) == pin, "copied bytes changed")

def selected_tar(archive, out):
    """Extract only Arrow C++/Python source and relevant top-level controls.
    No symlinks, hardlinks, devices, executable permissions or archive metadata.
    """
    count = total = 0
    seen = set()
    top = None
    with tarfile.open(archive, "r:gz") as tar:
        for m in tar:
            name = m.name.rstrip("/")
            parts = relative_name(name).parts
            if top is None:
                top = parts[0]
            checked(parts[0] == top, "archive has multiple roots")
            if len(parts) < 2:
                continue
            role = "/".join(parts[1:])
            wanted = (role == "cpp" or role == "python" or
                      role.startswith("cpp/") or role.startswith("python/") or
                      role in ("LICENSE.txt", "NOTICE.txt", "README.md"))
            if not wanted:
                continue
            checked(role not in seen, "duplicate selected tar name")
            seen.add(role)
            dest = out.joinpath(*relative_name(role).parts)
            if m.isdir():
                dest.mkdir(parents=True, exist_ok=True)
                continue
            checked(m.isfile() and not m.issym() and not m.islnk(),
                    "unsupported selected tar member: " + role)
            checked(0 <= m.size <= 64 * 1024 * 1024, "tar member exceeds cap")
            total += m.size
            count += 1
            checked(total <= 512 * 1024 * 1024 and count <= 50000,
                    "selected source cap exceeded")
            dest.parent.mkdir(parents=True, exist_ok=True)
            f = tar.extractfile(m)
            checked(f is not None, "selected regular tar body missing")
            with f, dest.open("xb") as target:
                shutil.copyfileobj(f, target)
            checked(dest.stat().st_size == m.size, "tar member size mismatch")
    return count, total

def stage_source(args):
    arc = exact_archive(args.archive, "arrow-source")
    out = new_root(args.out)
    count, total = selected_tar(arc, out)
    verify_rows(out, LOCK["selectedSource"])
    print(json.dumps({"stage": "source-only", "selected_files": count,
                      "selected_bytes": total, "pinned_source_rows": len(LOCK["selectedSource"])}))

def stage_context(source, profile, dest, rows):
    dest.mkdir(mode=0o700)
    for name, pin, git, provenance in rows:
        if provenance == "restored-profile":
            p = verify_file(profile, "integrated/python/" + name, pin)
        else:
            checked(provenance == "restored-official", "unknown context provenance")
            p = verify_file(source, "python/" + name, pin)
        body = p.read_bytes()
        checked(hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest()
                == git, "source Git blob mismatch: " + name)
        copy_verified(p, dest / name, pin)

def stage_cython(wheel, host):
    host.mkdir(mode=0o700)
    expected = dict(LOCK["host"])
    checked(len(expected) == 291, "host role count")
    with zipfile.ZipFile(wheel) as z:
        infos = z.infolist()
        checked(len({i.filename for i in infos}) == len(infos), "duplicate wheel names")
        for name, pin in expected.items():
            relative_name(name)
            i = z.getinfo(name)
            mode = i.external_attr >> 16
            checked(not i.is_dir() and (stat.S_IFMT(mode) in (0, stat.S_IFREG))
                    and i.file_size == pin[0], "unexpected wheel member")
            body = z.read(i)
            checked([len(body), hashlib.sha256(body).hexdigest()] == pin,
                    "wheel role pin mismatch")
            p = host / name
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open("xb") as f:
                f.write(body)
    verify_rows(host, LOCK["host"])

def child_policy():
    """Enforce the measured Linux/x86_64 child boundary, fail closed elsewhere."""
    checked(sys.platform.startswith("linux") and os.uname().machine == "x86_64",
            "bounded offline child profile requires Linux x86_64")
    signal.pthread_sigmask(signal.SIG_SETMASK, set())
    for key, cap in ((resource.RLIMIT_AS, 4 * 1024**3),
                     (resource.RLIMIT_CPU, 180),
                     (resource.RLIMIT_FSIZE, 128 * 1024**2),
                     (resource.RLIMIT_CORE, 0)):
        soft, hard = resource.getrlimit(key)
        cap = min([cap] + [v for v in (soft, hard) if v != resource.RLIM_INFINITY])
        resource.setrlimit(key, (cap, cap))
    class Filter(ctypes.Structure):
        _fields_ = [("code", ctypes.c_ushort), ("jt", ctypes.c_ubyte),
                    ("jf", ctypes.c_ubyte), ("k", ctypes.c_uint32)]
    class Program(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ushort), ("filters", ctypes.POINTER(Filter))]
    def ins(code, jt, jf, k):
        return Filter(code, jt, jf, k)
    # seccomp_data.arch / syscall number; reject non-x86_64 and x32.
    prog = [ins(0x20, 0, 0, 4), ins(0x15, 1, 0, 0xc000003e),
            ins(0x06, 0, 0, 0x80000000), ins(0x20, 0, 0, 0),
            ins(0x35, 0, 1, 0x40000000), ins(0x06, 0, 0, 0x00050001)]
    for nr in (41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,288,299,307,425):
        prog.extend((ins(0x15, 0, 1, nr), ins(0x06, 0, 0, 0x00050001)))
    prog.append(ins(0x06, 0, 0, 0x7fff0000))
    filters = (Filter * len(prog))(*prog)
    fp = Program(len(prog), filters)
    libc = ctypes.CDLL(None, use_errno=True)
    checked(libc.prctl(38, 1, 0, 0, 0) == 0 and
            libc.prctl(22, 2, ctypes.byref(fp), 0, 0) == 0 and
            libc.prctl(21, 0, 0, 0, 0) == 2, "offline child policy unavailable")

def run_child(argv, cwd, stdout, stderr, timeout):
    checked(sys.platform.startswith("linux") and os.uname().machine == "x86_64",
            "bounded offline child profile requires Linux x86_64")
    tmp = stdout.parent / "tmp"
    tmp.mkdir(mode=0o700, exist_ok=True)
    checked(tmp.is_dir() and not tmp.is_symlink(), "invalid private temp directory")
    env = {"PATH": os.defpath, "LANG": "C", "LC_ALL": "C", "TZ": "UTC",
           "HOME": str(stdout.parent), "TMPDIR": str(tmp)}
    signals = {signal.SIGINT, signal.SIGTERM}
    handlers = {sig: signal.getsignal(sig) for sig in signals}
    interrupted = False
    def interrupt(signum, frame):
        nonlocal interrupted
        if not interrupted:
            interrupted = True
            raise InterruptedError("child interrupted")
    for sig in signals:
        signal.signal(sig, interrupt)
    p = None
    owned = False
    mask_restored = False
    old = signal.pthread_sigmask(signal.SIG_BLOCK, signals)
    timed = False
    try:
        with stdout.open("xb") as o, stderr.open("xb") as e:
            p = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                 stdout=o, stderr=e, start_new_session=True,
                                 preexec_fn=child_policy, close_fds=True)
            owned = os.getpgid(p.pid) == p.pid and os.getsid(p.pid) == p.pid
            checked(owned, "compiler child group ownership failed")
            mask_restored = True
            signal.pthread_sigmask(signal.SIG_SETMASK, old)
            deadline = time.monotonic() + timeout
            # WNOWAIT retains the leader until the process group is cleaned.
            while os.waitid(os.P_PID, p.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is None:
                if time.monotonic() >= deadline:
                    timed = True
                    break
                time.sleep(0.05)
    finally:
        prior = signal.pthread_sigmask(signal.SIG_BLOCK, signals)
        try:
            if p is not None:
                checked(owned and os.getpgid(p.pid) == p.pid and os.getsid(p.pid) == p.pid,
                        "owned child group changed")
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait(timeout=10)
        finally:
            for sig, handler in handlers.items():
                signal.signal(sig, handler)
            signal.pthread_sigmask(signal.SIG_SETMASK, prior if mask_restored else old)
    return 124 if timed else p.returncode

def sourcegen(args):
    source, profile, numpy_site = map(root_path, (args.source, args.profile, args.numpy_site))
    verify_rows(numpy_site, LOCK["numpySite"])
    wheel = exact_archive(args.cython_wheel, "cython-wheel")
    out = new_root(args.out)
    host = out / "host"
    stage_cython(wheel, host)
    ctxlib, ctxext = out / "context-lib", out / "context-extensions"
    stage_context(source, profile, ctxlib, LOCK["contexts"]["lib"])
    stage_context(source, profile, ctxext, LOCK["contexts"]["extensions"])
    generated = out / "generated"
    generated.mkdir()
    expected = dict(LOCK["generated"])
    receipts = []
    python = str(Path(sys.executable).resolve())
    for module in LOCK["generatedRoles"]:
        context = ctxlib if module == "lib" else ctxext
        target = generated / (module + ".cpp")
        argv = [python, "-E", "-s", "-B", "-S", str(host / "cython.py"),
                "--cplus", "--warning-errors", "--no-c-in-traceback",
                "--directive", "embedsignature=True", "--working", str(context),
                "--output-file", str(target), "--include-dir", str(context),
                "--include-dir", str(numpy_site), "-M",
                str(context / "pyarrow" / (module + ".pyx"))]
        rc = run_child(argv, context, out / (module + ".stdout"),
                       out / (module + ".stderr"), 120)
        row = {"module": module, "child": rc, "output": None, "exact": False}
        if target.is_file():
            row["output"] = file_pin(target)
            row["exact"] = row["output"] == expected[target.name]
        try:
            dep = generated / (module + ".cpp.dep")
            row["dependency_roles"] = dep_roles(dep, context / "pyarrow" / (module + ".pyx"),
                                                  target, context,
                                                  {"context": context, "host": host, "numpy": numpy_site})
            known = {"context": dict((r[0],r[1]) for r in LOCK["contexts"]["lib" if module=="lib" else "extensions"]),
                     "host": dict(LOCK["host"]), "numpy": dict(LOCK["numpySite"])}
            row["exact"] = row["exact"] and len(row["dependency_roles"]) == LOCK["sourcegenDepCounts"][module] and all(
                known[k].get(n) == pin for k,n,pin in row["dependency_roles"])
        except (OSError, ValueError) as exc:
            row["exact"] = False
            row["observer_error"] = str(exc)
        receipts.append(row)
        if rc or not row["exact"]:
            write_json(out / "sourcegen-receipt.json", {"GO": False, "roles": receipts})
            return 2
    api = out / "api" / "arrow" / "python"
    for name in ("lib.h", "lib_api.h"):
        p = verify_file(generated, name, expected[name])
        copy_verified(p, api / name, expected[name])
    write_json(out / "sourcegen-receipt.json", {"GO": True, "roles": receipts,
                                                "target_native": False, "guest": False})
    print(json.dumps({"stage": "sourcegen-only", "GO": True, "modules": 6}))
    return 0

def compile_roots(args):
    roots = {k: root_path(getattr(args, k)) for k in
             ("source", "profile", "arrow_config", "snappy_config", "zlib_include",
              "cpython_include", "numpy_include", "sdk", "generated", "api")}
    for k, rows in (("source", LOCK["selectedSource"]), ("profile", LOCK["profile"]),
                    ("arrow_config", LOCK["arrowConfig"]), ("snappy_config", LOCK["snappy"]),
                    ("zlib_include", LOCK["zlib"]), ("cpython_include", LOCK["cpython"]),
                    ("numpy_include", LOCK["numpy"]), ("sdk", LOCK["sdk"]),
                    ("generated", LOCK["generated"])):
        verify_rows(roots[k], rows)
    for name, pin in LOCK["generated"]:
        if name.endswith(".h"):
            verify_file(roots["api"], "arrow/python/" + name, pin)
    checked((roots["sdk"] / "bin/clang++").is_file(), "SDK clang++ absent")
    checked((roots["sdk"] / "share/wasi-sysroot").is_dir(), "SDK sysroot absent")
    return roots

def dep_roles(dep, source, obj, cwd, roots):
    raw = dep.read_text(encoding="utf-8").replace("\\\n", " ")
    before, sep, body = raw.partition(":")
    checked(sep and (cwd / before.strip()).resolve() == obj, "dependency target mismatch")
    found = []
    for token in shlex.split(body):
        p = (cwd / token).resolve(strict=True)
        labels = [(k, v) for k, v in roots.items() if p.is_relative_to(v)]
        checked(labels, "dependency outside explicit input roots")
        label, base = max(labels, key=lambda kv: len(str(kv[1])))
        found.append([label, p.relative_to(base).as_posix(), file_pin(p)])
    checked(any((roots[k] / n).resolve() == source for k, n, pin in found),
            "actual selected source missing from dependency file")
    checked(len({(k, name) for k, name, pin in found}) == len(found),
            "duplicate dependency roles")
    return found

def verified_arrow_archive(path):
    a = next(x for x in LOCK["archives"] if x["id"] == "arrow-source")
    p = Path(path).resolve(strict=True)
    with p.open("rb") as f:
        b = f.read(a["size"] + 1)
    checked([len(b), hashlib.sha256(b).hexdigest()] == [a["size"], a["sha256"]],
            "official Arrow archive pin mismatch")
    return b

def verify_source_dependency_members(archive, needed):
    remaining = dict(needed)
    seen = set()
    top = None
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as z:
        for i in z:
            parts = relative_name(i.name.rstrip("/")).parts
            if top is None:
                top = parts[0]
            checked(parts[0] == top, "official archive root mismatch")
            name = "/".join(parts[1:])
            if name not in needed:
                continue
            checked(name not in seen, "duplicate official source dependency member")
            seen.add(name)
            pin = remaining.pop(name)
            checked(i.isfile() and not i.issym() and not i.islnk() and i.size == pin[0],
                    "official source dependency member mismatch: " + name)
            f = z.extractfile(i)
            checked(f is not None, "missing official source dependency")
            with f:
                data = f.read(pin[0] + 1)
            checked([len(data), hashlib.sha256(data).hexdigest()] == pin,
                    "actual source dependency differs from official archive: " + name)
    checked(not remaining, "source dependency absent from verified archive")
    return len(needed)

def compile_selected(args):
    roots = compile_roots(args)
    archive = verified_arrow_archive(args.arrow_archive)
    out = new_root(args.out)
    clang = roots["sdk"] / "bin/clang++"
    rc = run_child([str(clang), "--version"], out, out / "compiler-version.stdout",
                   out / "compiler-version.stderr", 10)
    version = (out / "compiler-version.stdout").read_text(encoding="utf-8")
    checked(rc == 0 and "23.1.0" in version and "wasi-sdk" in version,
            "compiler version differs from measured SDK")
    sdk = roots["sdk"]
    srcroot = roots["source"]
    includes = ["-I" + str(roots["profile"] / "integrated/cpp/src"),
                "-I" + str(roots["arrow_config"]), "-I" + str(srcroot / "cpp/src"),
                "-I" + str(srcroot / "cpp/src/generated"),
                "-I" + str(srcroot / "python/pyarrow/src"), "-I" + str(roots["api"]),
                "-I" + str(roots["cpython_include"]), "-isystem", str(roots["numpy_include"]),
                "-isystem", str(roots["snappy_config"]), "-isystem", str(roots["zlib_include"])]
    choices = ["generated:" + x for x in LOCK["generatedRoles"]] + [
        "helper:" + x for x in LOCK["helperRoles"]]
    roles = args.role or choices
    checked(len(roles) == len(set(roles)) and set(roles) <= set(choices), "unknown or duplicate role")
    seen = []
    official_needed = {}
    known = {k: dict((r[0],r[1]) for r in LOCK[lk]) for k,lk in (
        ("profile","profile"),("arrow_config","arrowConfig"),("snappy_config","snappy"),
        ("zlib_include","zlib"),("cpython_include","cpython"),("numpy_include","numpy"),
        ("sdk","sdk"),("generated","generated"))}
    known["api"] = {"arrow/python/"+n:p for n,p in LOCK["generated"] if n.endswith(".h")}
    for role in roles:
        kind, name = role.split(":")
        src = (roots["generated"] / (name + ".cpp") if kind == "generated" else
               srcroot / "python/pyarrow/src/arrow/python" / (name + ".cc"))
        obj = out / (kind + "-" + name + ".o")
        dep = out / (kind + "-" + name + ".d")
        flags = list(LOCK["compilerFlags"])
        if kind == "helper":
            flags.insert(flags.index("-std=c++17") + 1, "-DARROW_PYTHON_EXPORTING")
            if name == "pyarrow":
                flags.insert(flags.index("-std=c++17") + 2, "-Wno-cast-qual")
        argv = [str(clang), "--target=wasm32-wasip1",
                "--sysroot=" + str(sdk / "share/wasi-sysroot"), "--no-default-config",
                *flags, *includes, "-MD", "-MF", str(dep), "-MT", str(obj),
                "-o", str(obj), "-c", str(src)]
        rc = run_child(argv, out, out / (obj.name + ".stdout"), out / (obj.name + ".stderr"), 200)
        row = {"role": role, "child": rc, "GO": False}
        try:
            if obj.is_file():
                with obj.open("rb") as f:
                    checked(f.read(8) == b"\0asm\1\0\0\0", "not a Wasm object")
                row["object"] = file_pin(obj)
            if dep.is_file():
                row["dependency_roles"] = dep_roles(dep, src, obj, out, roots)
                observed_sdk = []
                for k,n,pin in row["dependency_roles"]:
                    if k == "source":
                        checked(n not in official_needed or official_needed[n] == pin,
                                "source dependency changed across roles")
                        official_needed[n] = pin
                    elif k == "sdk" and n not in known["sdk"]:
                        observed_sdk.append(n)
                    else:
                        checked(known[k].get(n) == pin, "unbound non-SDK dependency: "+k+"/"+n)
                row["observed_unpinned_sdk_roles"] = observed_sdk
                if role == "helper:pyarrow":
                    checked(any(k == "api" and n.endswith("lib_api.h")
                                for k, n, pin in row["dependency_roles"]),
                            "genuine generated API overlay not selected")
            row["GO"] = rc == 0 and "object" in row and "dependency_roles" in row
        except (OSError, ValueError) as exc:
            row["observer_error"] = str(exc)
        seen.append(row)
        write_json(out / ("receipt-" + obj.stem + ".json"), row)
    archive_hold = None
    try:
        source_count = verify_source_dependency_members(archive, official_needed)
    except (OSError, ValueError, tarfile.TarError) as exc:
        source_count = 0
        archive_hold = str(exc)
    go = all(x["GO"] for x in seen) and len(seen) == len(roles) and not archive_hold
    write_json(out / "compile-receipt.json", {"GO": go, "roles": seen,
              "scope": "selected compile-only; full SDK provenance incomplete",
              "official_source_dependencies_verified": source_count,
              "official_source_observer_hold": archive_hold,
              "sdk_header_identity": "observed exact per-file byte pins, not independently pinned SDK archive",
              "link": False, "guest": False})
    print(json.dumps({"stage": "compile-only", "GO": go, "objects": sum(r["GO"] for r in seen)}))
    return 0 if go else 2

def add_compile_args(p):
    for name in ("source", "profile", "arrow-config", "snappy-config", "zlib-include",
                 "cpython-include", "numpy-include", "sdk", "generated", "api"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--arrow-archive", required=True)

# The separate manifest records measured stock provider role candidates, not a full link.
PROVIDER_LOCK_PIN = [233510,"b65a6e27091ab0e69db3d06ba5435581b1a6b54042a0c3e589f59edab13fd163"]
PROVIDER_FLAGS = ["-DARROW_EXPORTING","-DARROW_WITH_TIMING_TESTS","--no-default-config","-fexceptions","-fwasm-exceptions","-mllvm","-wasm-use-legacy-eh=false","-mllvm","-wasm-enable-sjlj","-Qunused-arguments","-fcolor-diagnostics","-Wall","-Wno-unknown-warning-option","-Wno-pass-failed","-O3","-DNDEBUG","-O2","-std=c++17","-fPIC"]

ACERO_PROVIDER_FLAGS = ["-DARROW_ACERO_EXPORTING", *PROVIDER_FLAGS[1:]]
DATASET_PROVIDER_FLAGS = ["-DARROW_DS_EXPORTING", *PROVIDER_FLAGS[1:]]
PYTHON_PROVIDER_FLAGS = ['--no-default-config', '-fexceptions', '-fwasm-exceptions', '-mllvm', '-wasm-use-legacy-eh=false', '-mllvm', '-wasm-enable-sjlj', '-Qunused-arguments', '-fcolor-diagnostics', '-Wall', '-Wno-unknown-warning-option', '-Wno-pass-failed', '-fno-omit-frame-pointer', '-Wno-unused-variable', '-Wno-maybe-uninitialized', '-Wno-parentheses-equality', '-Wno-constant-logical-operand', '-Wno-missing-declarations', '-Wno-sometimes-uninitialized', '-Wno-return-type-c-linkage', '-O3', '-DNDEBUG', '-O2', '-std=c++17', '-DARROW_PYTHON_EXPORTING', '-fPIC']
PROVIDER_PROFILES = {"core": PROVIDER_FLAGS, "acero": ACERO_PROVIDER_FLAGS, "dataset": DATASET_PROVIDER_FLAGS, "python": PYTHON_PROVIDER_FLAGS}

def load_provider_lock(path=None):
    path = Path(path) if path else HERE / "providers.lock.json"
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        a = os.fstat(fd)
        checked(stat.S_ISREG(a.st_mode) and a.st_nlink == 1 and a.st_size == PROVIDER_LOCK_PIN[0],
                "provider lock is not the pinned regular file")
        raw = os.pread(fd, a.st_size + 1, 0)
        b = os.fstat(fd)
        checked((a.st_dev, a.st_ino, a.st_size, a.st_mtime_ns, a.st_ctime_ns) ==
                (b.st_dev, b.st_ino, b.st_size, b.st_mtime_ns, b.st_ctime_ns)
                and [len(raw), hashlib.sha256(raw).hexdigest()] == PROVIDER_LOCK_PIN,
                "provider lock changed or differs from pin")
        checked(os.path.samestat(os.lstat(path), b), "provider lock name changed")
    finally:
        os.close(fd)
    p = json.loads(raw)
    checked(p["schema"] == "lx.arrow2000.wasi-provider-candidates/v9" and
            p["target"] == "wasm32-wasip1" and p["profile"]["host"] == "linux-x86_64" and
            p["profile"]["flags"] == PROVIDER_FLAGS and
            p["profile"]["flagsByRole"] == PROVIDER_PROFILES, "provider profile mismatch")
    archive = next(x for x in LOCK["archives"] if x["id"] == "arrow-source")
    checked([p["upstream"]["bytes"], p["upstream"]["sha256"]] ==
            [archive["size"], archive["sha256"]], "provider upstream pin mismatch")
    groups = {g["id"]: g for g in p["groups"]}
    roles = {r["path"]: r for r in p["roles"]}
    checked(len(groups) == 27 and len(roles) == len(p["roles"]) == 130,
            "provider roster size or duplicate")
    for n, r in roles.items():
        relative_name(n)
        checked(re.fullmatch(r"(?:cpp/src/arrow/(?:compute/[a-zA-Z0-9_/]+|acero/[a-zA-Z0-9_/]+|dataset/[a-zA-Z0-9_/]+|table|record_batch|c/bridge|array/builder_base|datum|buffer|util/(?:fixed_width_internal|bit_block_counter|bitmap_ops|bit_util|bit_run_reader|basic_decimal|decimal))|python/pyarrow/src/arrow/python/[a-zA-Z0-9_/]+)[.]cc", n) is not None
                and r["group"] in groups and r["profile"] in PROVIDER_PROFILES
                and r["profile"] == groups[r["group"]]["profile"]
                and (r["profile"] == "acero") == n.startswith("cpp/src/arrow/acero/")
                and (r["profile"] == "dataset") == n.startswith("cpp/src/arrow/dataset/")
                and (r["profile"] == "python") == n.startswith("python/pyarrow/src/arrow/python/")
                and 0 < r["bytes"] <= 1024 * 1024
                and re.fullmatch("[0-9a-f]{64}", r["sha256"])
                and re.fullmatch("[0-9a-f]{40}", r["gitBlob"]),
                "invalid provider source role: " + n)
    owners = p["measuredExpectedOwner"]
    checked(len(owners) == len({r["symbol"] for r in owners}) == 379, "provider owner roster")
    for r in owners:
        checked(r["source"] in roles and r["group"] == roles[r["source"]]["group"]
                and r["symbol"].startswith("_ZN") and len(r["wire"]) == 2
                and all(isinstance(v, int) for w in r["wire"] for v in w)
                and ((r.get("priorReferenceKinds") and all(len(v) == 3 and v[2] > 0
                for v in r["priorReferenceKinds"])) or (r.get("priorReferenceClass") == [0, 0]
                and type(r.get("priorRoleSymbolOccurrences")) is int and r["priorRoleSymbolOccurrences"] > 0)),
                "invalid measured provider wire or reference evidence")
    for group, names, rows, refs in (("bit-utilities", 16, 145, 4879), ("decimal-utilities", 97, 263, 3233),
                              ("datum-builder-buffer", 29, 258, 1580)):
        measured = [r for r in owners if r["group"] == group]
        checked(len(measured) == names and sum(r["priorRoleSymbolOccurrences"] for r in measured) == rows
                and sum(v[2] for r in measured for v in r["priorReferenceKinds"] if v[:2] == [0, 0]) == refs
                and all(r["actualFlags"] == 0 and type(r["physicalCodeIndex"]) is int
                        and r["physicalCodeIndex"] >= 0 for r in measured),
                "bit/decimal/datum-builder-buffer measured strong provider evidence mismatch")
    for k, g in groups.items():
        checked(sum(r["group"] == k for r in roles.values()) == g["count"] and
                sum(r["group"] == k for r in owners) == g["measuredExpectedOwners"],
                "provider group mismatch")
    checked(sum(any(v[0] == 0 and v[1] == 0 for v in r.get("priorReferenceKinds", []))
                or r.get("priorReferenceClass") == [0, 0] for r in owners) == 373,
                "prior reference classification mismatch")
    weak = p["measuredWeakCandidates"]
    checked(len(weak) == len({r["symbol"] for r in weak}) == 8 and
            not {r["symbol"] for r in weak} & {r["symbol"] for r in owners},
            "separate weak candidate roster")
    for r in weak:
        checked(r["source"] in roles and r["group"] == roles[r["source"]]["group"] == "python-helper-residual"
                and r["symbol"].startswith("_ZN") and r["actualFlags"] == 5
                and len(r["wire"]) == 2 and all(isinstance(v,int) for w in r["wire"] for v in w)
                and all(len(v)==3 and v[0]==v[1]==0 and v[2]>0 for v in r["priorReferenceKinds"])
                and type(r["physicalCodeIndex"]) is int and r["physicalCodeIndex"] >= 0
                and len(r["comdat"]) == 1 and r["comdat"][0][0] == r["symbol"]
                and [1,r["physicalCodeIndex"]] in r["comdat"][0][2],
                "actual weak CODE/COMDAT candidate profile")
    checked(sum(v[2] for r in weak for v in r["priorReferenceKinds"]) == 23 and
            sum(g.get("measuredWeakCandidates",0) for g in groups.values())==8 and
            not p["evidence"]["writerPythonHelperExpansion"]["pythonHelperResidual"]["strongOnlyTargetGO"],
            "weak candidates are not strong-only target GO")
    missing = p["measuredScopedMissingCandidates"]
    checked(len(missing) == len({r["symbol"] for r in missing}) == 3 and
            not {r["symbol"] for r in missing} & {r["symbol"] for r in owners + weak} and
            sum(r["priorRoleSymbolOccurrences"] for r in missing) == 13 and
            sum(r["priorCodeIndexRelocations"] for r in missing) == 193,
            "separate free Builder scoped HOLD roster")
    for r in missing:
        checked(r["group"] == "datum-builder-buffer" and r["priorState"] == "outside_selected_bridge_unknown"
                and r["symbol"].startswith("_ZN") and len(r["wire"]) == 2
                and all(isinstance(v, int) for w in r["wire"] for v in w)
                and type(r["priorRoleSymbolOccurrences"]) is int and r["priorRoleSymbolOccurrences"] > 0
                and type(r["priorCodeIndexRelocations"]) is int and r["priorCodeIndexRelocations"] > 0
                and r["observedCurrentGroupDefinitions"] == r["observedCurrentGroupUses"] == [],
                "scoped missing owner is not global absence")
    observed = p["priorObservedStrongDefinitions"]
    checked(len(observed) == len({r["symbol"] for r in observed}) == 14, "observed strong roster")
    for r in observed:
        checked(r["source"] in roles and r["symbol"].startswith("_ZN")
                and len(r["wire"]) == 2 and all(isinstance(v, int) for w in r["wire"] for v in w)
                and type(r["flags"]) is int and not r["flags"] & 19, "invalid observed strong definition")
    return p

def selected_provider_roles(p, groups, roles, require_explicit=False):
    groups = groups or []
    roles = roles or []
    known = {r["path"]: r for r in p["roles"]}
    allowed = {g["id"] for g in p["groups"]}
    checked(len(groups) == len(set(groups)) and set(groups) <= allowed and
            len(roles) == len(set(roles)) and set(roles) <= set(known),
            "unknown or duplicate provider group/role")
    checked(not require_explicit or groups or roles,
            "compile-providers requires an explicit --group or --role")
    if not groups and not roles:
        return list(p["roles"])
    selected = [r for r in p["roles"] if r["group"] in groups or r["path"] in roles]
    checked(not any(known[n]["group"] in groups for n in roles),
            "role already selected by group")
    checked(selected, "empty provider role selection")
    return selected

def provider_argv(roots, src, obj, dep, profile="core"):
    sdk = roots["sdk"]
    srcroot = roots["source"]
    checked(profile in PROVIDER_PROFILES, "unknown provider profile")
    flags = PROVIDER_PROFILES[profile]
    if profile == "python":
        return [str(sdk / "bin/clang++"), "--target=wasm32-wasip1", "--sysroot=" + str(sdk / "share/wasi-sysroot"),
                *flags, "-I" + str(roots["profile"] / "integrated/cpp/src"), "-I" + str(roots["arrow_config"]),
                "-I" + str(srcroot / "cpp/src"), "-I" + str(srcroot / "cpp/src/generated"),
                "-I" + str(srcroot / "python/pyarrow/src"), "-I" + str(roots["api"]),
                "-I" + str(roots["cpython_include"]), "-isystem", str(roots["numpy_include"]),
                "-isystem", str(roots["snappy_config"]), "-isystem", str(roots["zlib_include"]),
                "-MD", "-MF", str(dep), "-MT", str(obj), "-o", str(obj), "-c", str(src)]
    checked(flags[:3] == [{"core": "-DARROW_EXPORTING", "acero": "-DARROW_ACERO_EXPORTING", "dataset": "-DARROW_DS_EXPORTING"}[profile], "-DARROW_WITH_TIMING_TESTS",
                         "--no-default-config"], "provider flag order changed")
    return [str(sdk / "bin/clang++"),
            "-I" + str(roots["profile"] / "integrated/cpp/src"),
            "--target=wasm32-wasip1", "--sysroot=" + str(sdk / "share/wasi-sysroot"),
            *flags[:2], "-I" + str(roots["arrow_config"]),
            "-I" + str(srcroot / "cpp/src"), "-I" + str(srcroot / "cpp/src/generated"),
            *(["-I" + str(srcroot / "cpp/src/parquet"), "-isystem", str(roots["thrift_config"]),
               "-isystem", str(roots["thrift_source"]), "-isystem", str(roots["boost_include"])]
               if profile == "dataset" else []),
            *flags[2:], "-o", str(obj), "-c", str(src), "-MD", "-MF", str(dep), "-MT", str(obj)]

def provider_strong_target_hold(p, roles):
    selected = {r["path"] for r in roles}
    return any(w["source"] in selected for w in p["measuredWeakCandidates"])

def provider_scoped_missing(p, roles):
    selected_groups = {r["group"] for r in roles}
    return [r for r in p["measuredScopedMissingCandidates"] if r["group"] in selected_groups]

def provider_plan(args):
    p = load_provider_lock()
    roles = selected_provider_roles(p, args.group, args.role)
    paths = {r["path"] for r in roles}
    owners = [r for r in p["measuredExpectedOwner"] if r["source"] in paths]
    print(json.dumps({"stage": "source-only-plan", "target": p["target"],
                      "roles": roles, "flags": PROVIDER_PROFILES[roles[0]["profile"]] if len({r["profile"] for r in roles}) == 1 else None,
                      "flagsByProfile": {k: PROVIDER_PROFILES[k] for k in sorted({r["profile"] for r in roles})},
                      "priorObservedStrongDefinitions": [r for r in p["priorObservedStrongDefinitions"] if r["source"] in paths],
                      "priorMeasuredOwners": owners,
                      "priorMeasuredWeakCandidates": [r for r in p["measuredWeakCandidates"] if r["source"] in paths],
                      "priorStrongOnlyTargetHOLD": provider_strong_target_hold(p, roles),
                      "priorScopedMissingOwnerCandidates": provider_scoped_missing(p, roles),
                      "priorScopedMissingOwnerHOLD": bool(provider_scoped_missing(p, roles)),
                      "native": False,
                      "link": False, "guest": False, "site": False}))
    return 0

def compile_providers(args):
    p = load_provider_lock()
    roles = selected_provider_roles(p, args.group, args.role, require_explicit=True)
    roots = {k: root_path(getattr(args, k)) for k in
             ("source", "profile", "arrow_config", "sdk")}
    for k, rows in (("profile", LOCK["profile"]), ("arrow_config", LOCK["arrowConfig"]),
                    ("sdk", LOCK["sdk"])):
        verify_rows(roots[k], rows)
    profiles = {r["profile"] for r in roles}
    if "dataset" in profiles:
        for k in ("thrift_config", "thrift_source", "boost_include"):
            checked(getattr(args, k), "dataset profile requires explicit " + k)
            roots[k] = root_path(getattr(args, k))
        # In the measured dataset compiles these explicit search roots had no selected dependency.
        # If a future build selects any of their contents, fail closed rather than claim unpinned provenance.
    if "python" in profiles:
        for k, lk in (("cpython_include", "cpython"), ("numpy_include", "numpy"),
                      ("snappy_config", "snappy"), ("zlib_include", "zlib")):
            checked(getattr(args, k), "python profile requires explicit " + k)
            roots[k] = root_path(getattr(args, k)); verify_rows(roots[k], LOCK[lk])
        checked(args.api, "python profile requires explicit generated API root")
        roots["api"] = root_path(args.api)
        for n, pin in LOCK["generated"]:
            if n.endswith(".h"): verify_file(roots["api"], "arrow/python/" + n, pin)
    config = named_file(roots["arrow_config"], "arrow/util/config.h").read_text(encoding="utf-8")
    checked(re.search(r"^\s*#\s*define\s+ARROW_COMPUTE(?:\s|$)", config, re.M)
            and not re.search(r"^\s*#\s*define\s+ARROW_ENABLE_THREADING(?:\s|$)", config, re.M),
            "measured compute/no-thread profile not active")
    source_pins = {r["path"]: [r["bytes"], r["sha256"]] for r in roles}
    for n, pin in source_pins.items():
        verify_file(roots["source"], n, pin)
    archive = verified_arrow_archive(args.arrow_archive)
    checked(verify_source_dependency_members(archive, source_pins) == len(roles),
            "provider source archive identity")
    clang = roots["sdk"] / "bin/clang++"
    checked(clang.is_file() and (roots["sdk"] / "share/wasi-sysroot").is_dir(),
            "SDK compiler or sysroot absent")
    os.umask(0o077)
    out = new_root(args.out)
    rc = run_child([str(clang), "--version"], out, out / "compiler-version.stdout",
                   out / "compiler-version.stderr", 10)
    version = (out / "compiler-version.stdout").read_text(encoding="utf-8")
    checked(rc == 0 and "23.1.0" in version and "wasi-sdk" in version,
            "compiler version differs from measured SDK")
    known = {k: {n: pin for n, pin in LOCK[lk]} for k, lk in
             (("profile", "profile"), ("arrow_config", "arrowConfig"), ("sdk", "sdk"))}
    if "python" in profiles:
        for k, lk in (("cpython_include", "cpython"), ("numpy_include", "numpy"),
                      ("snappy_config", "snappy"), ("zlib_include", "zlib")):
            known[k] = dict(LOCK[lk])
        known["api"] = {"arrow/python/" + n: pin for n, pin in LOCK["generated"] if n.endswith(".h")}
    official_needed = dict(source_pins)
    seen = []
    for r in roles:
        name = r["path"]
        src = verify_file(roots["source"], name, source_pins[name])
        leaf = name.removeprefix("cpp/src/").replace("/", "__")
        obj, dep = out / (leaf + ".obj"), out / (leaf + ".obj.d")
        argv = provider_argv(roots, src, obj, dep, r["profile"])
        row = {"source": name, "group": r["group"], "profile": r["profile"], "GO": False}
        try:
            row["child"] = run_child(argv, out, out / (obj.name + ".stdout"),
                                     out / (obj.name + ".stderr"), 200)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            row["child_observer_hold"] = str(exc)
        try:
            if obj.is_file():
                with obj.open("rb") as f:
                    checked(f.read(8) == b"\0asm\1\0\0\0", "not a Wasm object")
                row["object"] = file_pin(obj)
            if dep.is_file():
                row["dependency_roles"] = dep_roles(dep, src, obj, out, roots)
                observed_sdk = []
                for k, n, pin in row["dependency_roles"]:
                    if k == "source":
                        checked(n != "cpp/src/arrow/util/io_util.h",
                                "stock signal-unsafe header selected instead of profile")
                        checked(official_needed.get(n, pin) == pin,
                                "source dependency changed across roles")
                        official_needed[n] = pin
                    elif k == "sdk" and n not in known["sdk"]:
                        observed_sdk.append(n)
                    else:
                        checked(k in known and known[k].get(n) == pin, "unbound non-SDK dependency: " + k + "/" + n)
                row["observed_unpinned_sdk_roles"] = observed_sdk
            row["GO"] = row.get("child") == 0 and "object" in row and "dependency_roles" in row
        except (OSError, ValueError) as exc:
            row["observer_hold"] = str(exc)
        seen.append(row)
        write_json(out / (leaf + ".receipt.json"), row)
    archive_hold = None
    try:
        source_count = verify_source_dependency_members(archive, official_needed)
    except (OSError, ValueError, tarfile.TarError) as exc:
        source_count, archive_hold = 0, str(exc)
    go = len(seen) == len(roles) and all(r["GO"] for r in seen) and not archive_hold
    write_json(out / "provider-compile-receipt.json",
               {"GO": go, "scope": "stock provider compile-only; complete SDK provenance unbound",
                "roles": seen, "official_source_dependencies_verified": source_count,
                "official_source_observer_hold": archive_hold,
                "prior_owner_wires": "manifest prior independently measured strong and separately weak candidate evidence; not re-decoded by this CLI",
                "priorStrongOnlyTargetHOLD": provider_strong_target_hold(p, roles),
                "priorScopedMissingOwnerCandidates": provider_scoped_missing(p, roles),
                "priorScopedMissingOwnerHOLD": bool(provider_scoped_missing(p, roles)),
                "link": False, "guest": False, "site": False})
    print(json.dumps({"stage": "compile-only", "GO": go, "objects": sum(r["GO"] for r in seen),
                      "priorStrongOnlyTargetHOLD": provider_strong_target_hold(p, roles)}))
    return 0 if go else 2

def add_provider_select_args(p):
    p.add_argument("--group", action="append")
    p.add_argument("--role", action="append")

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="op", required=True)
    ark = sub.add_parser("verify-archive")
    ark.add_argument("role", choices=[a["id"] for a in LOCK["archives"]])
    ark.add_argument("archive")
    st = sub.add_parser("stage-source")
    st.add_argument("--archive", required=True)
    st.add_argument("--out", required=True)
    sg = sub.add_parser("sourcegen")
    for name in ("source", "profile", "numpy-site", "cython-wheel", "out"):
        sg.add_argument("--" + name, required=True)
    pf = sub.add_parser("preflight")
    add_compile_args(pf)
    cc = sub.add_parser("compile")
    add_compile_args(cc)
    cc.add_argument("--out", required=True)
    cc.add_argument("--role", action="append")
    pp = sub.add_parser("plan-providers")
    add_provider_select_args(pp)
    pc = sub.add_parser("compile-providers")
    add_provider_select_args(pc)
    for name in ("source", "profile", "arrow-config", "sdk", "arrow-archive", "out"):
        pc.add_argument("--" + name, required=True)
    for name in ("thrift-config", "thrift-source", "boost-include", "cpython-include", "numpy-include",
                 "snappy-config", "zlib-include", "api"):
        pc.add_argument("--" + name)
    args = ap.parse_args(argv)
    try:
        if args.op == "verify-archive":
            exact_archive(args.archive, args.role)
            print(json.dumps({"GO": True, "role": args.role}))
        elif args.op == "stage-source":
            stage_source(args)
        elif args.op == "sourcegen":
            return sourcegen(args)
        elif args.op == "preflight":
            compile_roots(args)
            verified_arrow_archive(args.arrow_archive)
            print(json.dumps({"GO": True, "stage": "source-preflight"}))
        elif args.op == "plan-providers":
            return provider_plan(args)
        elif args.op == "compile-providers":
            return compile_providers(args)
        else:
            return compile_selected(args)
    except (ValueError, OSError, zipfile.BadZipFile, tarfile.TarError, subprocess.SubprocessError) as exc:
        print("HOLD: " + str(exc), file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
