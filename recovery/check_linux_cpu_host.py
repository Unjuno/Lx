"""Read-only preflight for LX CPU v1.1's four recorded Linux profiles.

Run: python3 -I -S -B recovery/check_linux_cpu_host.py [--probe-namespace]
     [--home base=PATH] [--home science-plus=PATH]
     [--home engineering-v1=PATH] [--home analysis-v1=PATH]

0 = recorded identities match and the fixed isolation probe succeeded, NOT
science execution or permission to deploy; 3 = blocked or incomplete;
1 = damaged evidence or input error; 2 = invalid arguments. No installation,
guest submission, host-state changes, DB access, runtime imports, or retries.
On a different host, qualify new identities separately, never reuse an old DB.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import stat
import subprocess
import sys


# These are archival data files, not executables. A new release must separately
# review and pin its evidence. Never infer an installed package from a lock.
LOGS = {
    "base": ("verification.jsonl", "ddc669eeed1e261fe3e259b62df2f5bc914ada593a6f875a04fc3ee5cc122b3e"),
    "science-plus": ("verification-science-plus.jsonl", "95d99cb678239d9538713e8b528931af52e55fa52d585bc93a7c5213fd133edb"),
    "engineering-v1": ("verification-engineering.jsonl", "3a822045ea82d5acdbe21a9279c90bb6fbdacb34791f53722c18fbc7e699b185"),
    "analysis-v1": ("verification-analysis.jsonl", "c2464bd61c16e08d2a68c0a80573e8fb460fa7f9b1d4160c48ca4e3e647de9b0"),
}
PY = "/usr/bin/python3.12"
BW = "/usr/bin/bwrap"
PL = "/usr/bin/prlimit"
LIBS = ("/usr/lib", "/usr/lib64")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, maximum=262144):
    s = path.lstat()
    need(stat.S_ISREG(s.st_mode) and 0 < s.st_size <= maximum, "invalid metadata file")
    return path.read_bytes()


def file_sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def norm(s):
    return re.sub("[-_.]+", "-", s).lower()


def reference(root):
    """Check original record, lock and adapter identities without importing LX."""
    folder = root / "recovery" / "linux-cpu"
    def lock(name):
        return json.loads(read(folder / (name + "-lock.json")))
    base = lock("wheel")
    staged = {
        "base": base, "science-plus": base + lock("science-extra"),
        "engineering-v1": lock("engineering"), "analysis-v1": lock("analysis"),
    }
    original = {}
    closure = {}
    for variant, (filename, pin) in LOGS.items():
        data = read(folder / filename)
        need(sha(data) == pin, filename + ": recorded hash mismatch")
        env = json.loads(data.splitlines()[0])
        cap = env["capabilities"]
        need(sha(canonical(cap)) == env["runtime_build"], variant + ": build mismatch")
        need(cap["trusted_local_code_only"] is True and cap["aggregate_memory_cap"] is False,
             "unrecognized trust scope")
        for src, digest in cap["adapter_sources"].items():
            need(sha(read(root / "dispatch" / src)) == digest, src + ": source mismatch")
        pins = staged[variant]
        if variant != "base":
            pins.sort(key=lambda p: norm(p["name"]))
        install = cap["installation"]
        need(install["lock_sha256"] == sha(canonical([lock("pip"), pins])),
             variant + ": wheel lock mismatch")
        names = {norm(p["name"]): p["version"] for p in pins}
        need(len(names) == len(pins) and names == install["packages"], variant + ": version set mismatch")
        for p in pins:
            need(closure.setdefault(norm(p["name"]), p) == p, "different shared wheel pins")
        original[variant] = env
    need(len(closure) == 114, "distribution count mismatch")
    return original


def check_home(home, expected):
    """Verify an operator-selected installation without importing any package."""
    s = home.lstat()
    need(stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid() and not s.st_mode & 0o077,
         "private, owned real directory required")
    manifest = json.loads(read(home / "installation.json"))
    need(canonical(manifest) == canonical(expected), "installation metadata differs")
    packages = home / "packages"
    need(stat.S_ISDIR(packages.lstat().st_mode), "invalid package root")
    rows, total = [], 0
    def fail(exc):
        raise exc
    for base, dirs, files in os.walk(packages, followlinks=False, onerror=fail):
        for name in dirs:
            need(stat.S_ISDIR((Path(base) / name).lstat().st_mode), "package directory link")
        for name in files:
            p = Path(base) / name
            st = p.lstat()
            total += st.st_size
            need(stat.S_ISREG(st.st_mode) and len(rows) < expected["files"] and
                 total <= expected["bytes"], "unexpected package entry or size")
            rows.append({"path": p.relative_to(packages).as_posix(), "bytes": st.st_size,
                         "sha256": file_sha(p)})
    rows.sort(key=lambda x: x["path"])
    need(total == expected["bytes"] and len(rows) == expected["files"] and
         sha(canonical(rows)) == expected["tree_sha256"], "package tree mismatch")


def namespace():
    """Opt-in fixed no-job smoke test. No user paths, shell, or fallback."""
    args = [PL, "--as=4294967296:4294967296", "--cpu=60:62", "--fsize=2097152:2097152",
            "--nofile=256:256", "--core=0:0", "--", BW,
            "--unshare-all", "--unshare-user", "--disable-userns", "--die-with-parent",
            "--new-session", "--cap-drop", "ALL", "--clearenv",
            "--ro-bind", "/usr/lib", "/usr/lib", "--ro-bind", "/usr/lib64", "/usr/lib64",
            "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
            "--ro-bind", PY, PY, "--proc", "/proc", "--dev", "/dev",
            "--size", "67108864", "--tmpfs", "/tmp", "--chdir", "/tmp", "--", PY,
            "-I", "-S", "-B", "-c", "import sys;print(sys.implementation.name,*sys.version_info[:3])"]
    try:
        r = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                           env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"ok": False, "reason": type(e).__name__}
    return {"ok": r.returncode == 0 and r.stdout.strip() == b"cpython 3 12 3",
            "exit": r.returncode, "diagnostic": r.stderr[:256].decode("utf-8", "replace")}


def inspect(root, homes, probe=False):
    ref = reference(root)
    reasons, results, binaries = [], {}, {}
    cap = ref["base"]["capabilities"]
    host = {"machine": platform.machine(), "libc": list(platform.libc_ver()),
            "python": platform.python_version()}
    if platform.system() != "Linux" or sys.implementation.name != "cpython" or host != cap["installation"]["host"]:
        reasons.append("host/interpreter differs from recorded Linux CPython identity")
    for path in [PY, BW, PL]:
        p = Path(path)
        value = file_sha(p) if p.is_file() and os.access(path, os.X_OK) else None
        binaries[path] = value
        if not value:
            reasons.append("missing executable: " + path)
        elif value != cap["host_binaries"][path]:
            reasons.append("binary differs: " + path)
    for path in LIBS:
        if not Path(path).is_dir():
            reasons.append("missing directory: " + path)
    tests = {}
    if not probe:
        reasons.append("isolation not tested; --probe-namespace is opt-in")
    elif reasons:
        reasons.append("isolation probe skipped: host prerequisites differ")
    else:
        tests["namespace"] = namespace()
        if not tests["namespace"]["ok"]:
            reasons.append("isolated CPython startup failed")
    for variant, env in ref.items():
        meta = env["capabilities"]["installation"]
        need(cap["host_binaries"] == env["capabilities"]["host_binaries"] and
             cap["installation"]["host"] == meta["host"], "inconsistent archived host")
        row = {"recorded_build": env["runtime_build"], "pinned_packages": len(meta["packages"]),
               "installed_tree": "NOT_CHECKED"}
        if variant in homes:
            try:
                check_home(homes[variant], meta)
                row["installed_tree"] = "MATCH"
            except (OSError, ValueError, TypeError, RecursionError) as exc:
                row["installed_tree"] = "MISMATCH"
                row["reason"] = str(exc) if type(exc) is ValueError else type(exc).__name__
        if row["installed_tree"] != "MATCH":
            reasons.append(variant + ": " + row["installed_tree"])
        results[variant] = row
    return {"schema": "lx.linux_cpu_host_preflight/v1",
            "status": "BLOCKED_OR_INCOMPLETE" if reasons else "MATCHED_PREREQUISITES_ONLY",
            "reasons": reasons, "profiles": results, "host": host, "host_binaries": binaries,
            "probes": tests, "new_scientific_runs": 0, "deployment_verified": False,
            "unreviewed_source_allowed": False, "aggregate_rss_certified": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--probe-namespace", action="store_true")
    p.add_argument("--home", action="append", default=[], metavar="VARIANT=PATH")
    args = p.parse_args()
    homes = {}
    for item in args.home:
        variant, _, path = item.partition("=")
        if not path or variant not in LOGS or variant in homes:
            p.error("expected one VARIANT=PATH per profile in " + ", ".join(LOGS))
        homes[variant] = Path(path)
    try:
        result = inspect(args.repo, homes, args.probe_namespace)
    except (OSError, KeyError, ValueError, TypeError, RecursionError) as exc:
        print(json.dumps({"status": "PREFLIGHT_ERROR", "reason": str(exc) if type(exc) is ValueError else type(exc).__name__}))
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 3 if result["reasons"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
