"""Build the pinned, no-import wasm32 diagnostic in a fresh local directory."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent
p = ArgumentParser(description=__doc__)
p.add_argument("upstream_files", type=Path)
p.add_argument("new_output", type=Path)
p.add_argument("--clang", default="clang")
p.add_argument("--lld", default="wasm-ld")
args = p.parse_args()
for binary in (args.clang, args.lld):
    version = subprocess.check_output([binary, "--version"], text=True, timeout=10)
    if "19.1.7" not in version:
        raise ValueError("this evidence is pinned to clang and lld 19.1.7")
args.new_output.mkdir(mode=0o700)
src = args.new_output / "fixture.c"
obj = args.new_output / "fixture.o"
wasm = args.new_output / "db2.wasm"
subprocess.run([sys.executable, "-IB", str(base / "derive_native_source.py"),
                str(args.upstream_files), str(src)], check=True, timeout=10)
subprocess.run([args.clang, "--target=wasm32-wasip1", "-std=c11", "-O2", "-ffreestanding",
                "-fno-builtin", "-ffp-contract=off", "-c", str(src), "-o", str(obj)], check=True, timeout=30)
exports = ["lx_signal", "lx_approx", "lx_detail", "lx_output", "lx_analyze", "lx_synthesize"]
subprocess.run([args.lld, "--no-entry", "--export-memory", "--initial-memory=131072",
                "--max-memory=131072", "--strip-all", *("--export="+name for name in exports),
                str(obj), "-o", str(wasm)], check=True, timeout=10)
if sha256(wasm.read_bytes()).hexdigest() != "f58fa78a7e2b6d0e35112ab6799f20e7ffc96f6d08fae067d24f30890afb4a78":
    raise ValueError("wasm32 output differs from the evidence; do not reuse the receipt")
