"""Create a complete private local LX installation from the pinned wheel pair.

The optional downloader fetches only public, hash-pinned runtime wheels.
No guest is executed, no existing installation is overwritten, and no Site
or remote execution service is contacted.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import shlex
import subprocess
import sys
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from prepare_native_runtime import LOCK, PINNED, prepare

def check_platform():
    if sys.version_info < (3, 11):
        raise ValueError("host Python 3.11 or newer is required")
    if sys.platform != "linux" or platform.machine() not in ("x86_64", "amd64"):
        raise ValueError("this pinned host runtime requires Linux x86_64")

def locked_wheels():
    rows = json.loads(LOCK.read_text(encoding="utf-8"))
    if len(rows) != len(PINNED) or {
        r["filename"]: (r["sha256"], r["bytes"]) for r in rows
    } != PINNED:
        raise ValueError("unexpected native wheel lock")
    for row in rows:
        u = urlparse(row["url"])
        if (u.scheme != "https" or u.hostname != "files.pythonhosted.org"
                or u.username or u.password or u.port or u.query or u.fragment
                or Path(u.path).name != row["filename"]):
            raise ValueError("unexpected pinned public wheel URL")
    return rows

def download_wheels(destination):
    """Download bounded bytes to a new private directory and verify before use."""
    destination = Path(destination)
    destination.mkdir(mode=0o700)
    try:
        for row in locked_wheels():
            target = destination / row["filename"]
            h = hashlib.sha256()
            count = 0
            request = Request(row["url"], headers={"User-Agent": "LX-pinned-runtime/1"})
            with urlopen(request, timeout=30) as response, target.open("xb") as out:
                final = urlparse(response.geturl())
                if final.scheme != "https" or final.hostname != "files.pythonhosted.org":
                    raise ValueError("unexpected wheel download redirect")
                while True:
                    block = response.read(min(1024 * 1024, row["bytes"] - count + 1))
                    if not block:
                        break
                    count += len(block)
                    if count > row["bytes"]:
                        raise ValueError("wheel download exceeds pinned length")
                    h.update(block)
                    out.write(block)
                out.flush()
                os.fsync(out.fileno())
            if count != row["bytes"] or h.hexdigest() != row["sha256"]:
                raise ValueError("wheel download integrity mismatch")
        return destination
    except BaseException:
        shutil.rmtree(destination)
        raise

def verify_prepared(runtime, dispatch):
    # Isolation disables user-site/PYTHONPATH injection into this verification.
    source = (
        "import sys,json;sys.path[:0]=sys.argv[1:];"
        "from native_engine import Engine;"
        "print(json.dumps(Engine().capabilities(),sort_keys=True))"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-S", "-c", source, str(dispatch), str(runtime)],
        check=True, text=True, capture_output=True, timeout=45,
    )
    return json.loads(result.stdout)

def launcher_source(dispatch, runtime, database):
    # The first Python interpreter is already isolated. A Python shebang that
    # re-execs itself would load inherited sitecustomize before that re-exec.
    source = (
        "import sys\n"
        "sys.path[:0] = " + repr([str(dispatch), str(runtime)]) + "\n"
        "from native_cli import main\n"
        "raise SystemExit(main(['--db', " + repr(str(database)) + ", *sys.argv[1:]]))\n"
    )
    return "#!/bin/sh\nexec " + shlex.quote(sys.executable) + " -I -S -c " + shlex.quote(source) + ' "$@"\n'

def setup(home, *, wheel_dir=None, download=False):
    check_platform()
    if (wheel_dir is None) == (not download):
        raise ValueError("choose exactly one of wheel_dir or download")
    home = Path(home).absolute()
    # mkdir is the no-overwrite decision, including an existing symlink.
    home.mkdir(mode=0o700)
    home = home.resolve()
    dispatch = Path(__file__).resolve().parent
    try:
        wheels = download_wheels(home / "wheels") if download else Path(wheel_dir).resolve()
        preparation = prepare(wheels, home / "runtime")
        capabilities = verify_prepared(home / "runtime", dispatch)
        from native_jobs import Jobs
        jobs = Jobs(home / "jobs.db", create=True)
        try:
            if jobs.pinned_build != capabilities["runtime_build"]:
                raise ValueError("adapter source changed during setup")
            identity = {"origin": jobs.origin, "runtime_build": jobs.pinned_build}
        finally:
            jobs.close()
        launcher = home / "lx"
        with launcher.open("x", encoding="utf-8") as out:
            out.write(launcher_source(dispatch, home / "runtime", home / "jobs.db"))
        launcher.chmod(0o700)
        manifest = {
            "schema": "lx.native.installation/v1",
            "execution_profile": "native-local-v1",
            **identity,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "host_python": platform.python_version(),
            "host_platform": "linux-x86_64",
            "source_directory": str(dispatch.parent),
            "launcher": str(launcher),
            "database": str(home / "jobs.db"),
            "runtime_directory": str(home / "runtime"),
            "runtime_files": preparation["files"],
            "runtime_expanded_bytes": preparation["expanded_bytes"],
            "guest_starts": 0,
            "downloads": bool(download),
        }
        with (home / "installation.json").open("x", encoding="utf-8") as out:
            json.dump(manifest, out, ensure_ascii=False, sort_keys=True, indent=2)
            out.write("\n")
        return manifest
    except BaseException:
        # Only this call's newly-created installation is removed.
        shutil.rmtree(home)
        raise

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--home", type=Path, required=True, help="new private installation directory")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--wheel-dir", type=Path, help="directory containing the exact reviewed wheel pair")
    group.add_argument("--download", action="store_true", help="fetch the two public pinned wheels")
    args = p.parse_args(argv)
    try:
        result = setup(args.home, wheel_dir=args.wheel_dir, download=args.download)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(json.dumps({"state": "failed", "error": type(error).__name__, "detail": str(error)}), file=sys.stderr)
        return 2
    print(json.dumps({"state": "initialized", **result}, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
