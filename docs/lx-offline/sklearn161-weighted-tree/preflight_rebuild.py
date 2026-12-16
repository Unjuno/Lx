"""Only audit the old tree build inputs. This entry never accepts --build."""
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
BUILDER="4a6c4f7a70fc8ab2cbf3883bf8d51f1fe6432f4f36e390a8a14f3315b7fd6a3b"

def main():
    if len(sys.argv)!=8:
        raise SystemExit("usage: python -IB preflight_rebuild.py BUILDER RUNTIME_ROOT BASE_SOURCES EXTRA_SOURCES WABT_BIN UNCREATED_DEST SUPPORT")
    builder,root,source,extra,wabt,dest,support=(Path(x).resolve() for x in sys.argv[1:])
    if dest.exists():
        raise ValueError("preflight output path must not exist")
    if sha256(builder.read_bytes()).hexdigest()!=BUILDER:
        raise ValueError("wrong builder")
    mem=next(int(l.split()[1]) for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemAvailable:"))
    free=shutil.disk_usage(dest.parent).free
    if mem<3*1024**2 or free<1024**3:
        raise ValueError("minimum available memory or isolated scratch floor not met")
    cmd=[sys.executable, "-IB",str(builder),str(root),str(source),str(extra),str(wabt),str(dest),"--support",str(support)]
    subprocess.run(cmd,check=True,timeout=30)
    if dest.exists():
        raise ValueError("unexpected build directory in inputs-only mode")

if __name__=="__main__":
    main()
