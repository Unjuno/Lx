#!/usr/bin/env python3
"""Relink the preserved archived LX command without writing to build inputs."""
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys

P, OUT = map(Path, sys.argv[1:])
P, OUT = P.resolve(strict=True), OUT.resolve(strict=True)
S = P / "upstream-src"
B = S / "build"
D = B / "l1-sklearn-tree-link"
W = B / "Python-3.15.2/cross-build/wasm32-wasip1"
SDK = B / "tools/wasi-sdk-34.0-x86_64-linux/bin"
SUFFIX = ".cpython-315-wasm32-wasi.so"

def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def pin(p, expect):
    actual = sha(p)
    assert actual == expect, (p, expect, actual)
    return actual

def run(args, filename, timeout, *, cwd=OUT, allowed=(0,)):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    out = subprocess.run(list(map(str, args)), cwd=cwd, env=env, text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         check=False, timeout=timeout)
    (OUT / filename).write_text(out.stdout)
    if out.returncode not in allowed:
        print(out.stdout[-6500:], flush=True); raise SystemExit(out.returncode or 2)
    return out

pin(D/"build.log", "9d85c653117d2b53d94e160d5b37f423a8f4dc67dcb507231eb660bcc91d33ca")
pin(D/"inittab.c", "6f174aaa627474c8998ec461cf1b947087770f5f1515fabdbe0f08d8bce2617d")
pin(D/"weak-allow-union.txt", "67c2536259dfe7321602bb3b081b89c39e3e275c5772c6afcee5928bc2851c3f")
pin(S/"scripts/gen_inittab_l1_linear.py", "327eb7815bd9de3a711bb288fe7f98fa995770324acd35e79b1876766670b7c8")
pin(S/"scripts/weak_duplicates.py", "11248f9e5ee9b28fd3bf323975e5233ecd48b747c67aa947937fead7b4cc6dd7")
pin(P/"kmeans-v56/metered.wasm", "03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652")
extra = {
    "scipy/fft/_duccfft/pyduccfft": "68c7184ba9e3cb4d24ee31cec6f7f924fe21c8db60e4c38f5ef02dbc9449e565",
    "scipy/optimize/_bglu_dense": "13d032b218d2d1b8deb06881b6c14d30d44d558e9a44ce338e9326d9256b53f8",
    "scipy/optimize/_highspy/_core": "74b42609e3638da9ec50006a8ebd2d14bf6600aebd2c4aebb9f76205f4174720",
    "scipy/optimize/_highspy/_highs_options": "9ba724a14b5d92d912079e6acb30e5e16a4b600a0930931b86e7a4c578b6386e",
}
paths = [(B/"scipy-modules"/(name+SUFFIX), digest) for name,digest in extra.items()]
lib = B/"scipy-build/scipy/optimize/_highspy/libhighs.a"
pin(lib, "60514d2b58c512c4695635df7c4711fd2de5d6041c7dda1f0e430bef9d109a9a")
for p,d in paths:
    pin(p,d)
    assert p.with_name(p.name+".deps").read_text().strip() == (str(lib) if "_highspy" in str(p) else "-lm" if "_bglu_dense" in p.name else "")

members = run([SDK/"llvm-ar","t",lib], "libhighs.members.log", 10).stdout.splitlines()
assert len(members)>50
member_digests = {}
for m in members:
    p = (lib.parent / m).resolve(strict=True)
    assert p.is_relative_to(lib.parent) and p.suffix==".o", p
    member_digests[str(p.relative_to(lib.parent))] = sha(p)
assert len(member_digests)==len(members)
(OUT/"libhighs.members.sha256.json").write_text(json.dumps(member_digests,sort_keys=True,indent=2)+"\n")
print(f"HiGHS thin-archive {len(members)} object digests captured",flush=True)

baseline = B/"l1-scipy-kmeans"
pin(baseline/"scipy/_lib/_uarray"/("_uarray"+SUFFIX),"68f18878120e4ab393fddf34a8fcdf7cb9da8539ac4790b22e6d5f1b2b6ad3cb")
overlay = OUT/"scipy-modules"
for path in sorted(baseline.rglob("*"+SUFFIX)):
    dest=overlay/path.relative_to(baseline)
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.symlink_to(path.resolve(strict=True))
for path, _ in paths:
    dest=overlay/path.relative_to(B/"scipy-modules")
    dest.parent.mkdir(parents=True,exist_ok=True)
    assert not dest.exists()
    dest.symlink_to(path)
group = {
    "numpy":B/"numpy-build","scipy":overlay,"pandas":B/"pandas-build",
    "PIL":B/"plot-modules/pillow","kiwisolver":B/"plot-modules/kiwisolver",
    "matplotlib":B/"plot-modules/matplotlib","contourpy":B/"plot-modules/contourpy",
    "sklearn":B/"sklearn-linear-modules",
}
run([sys.executable,"-B",S/"scripts/gen_inittab_l1_linear.py","--against",W/"Modules/config.c",
     OUT/"inittab.c",*(f"{n}={p}" for n,p in group.items())], "registry.log", 20)

def registrations(file):
    s = file.read_text()
    regs = re.findall(r'PyImport_AppendInittab\("([\w.]+)", (ctx_\d+)\);', s)
    names = {}
    for name, ctx in regs:
        assert name not in names
        match = re.search(r"static PyObject \*"+ctx+r'\(void\)\s*\{[^}]+?"'+re.escape(name)+r'"[^}]+?PyInit_(\w+)\(\);',s)
        assert match, (name,ctx)
        names[name] = match.group(1)
    assert names
    return names

before, after = registrations(D/"inittab.c"), registrations(OUT/"inittab.c")
assert len(before) == 133 and len(after) == 137
previous = Path("/tmp/lx-linprog-link-v2-20261215")/"registration.json"
pin(previous,"7b3ab726dabf6346df68202348dd47f6e2556db8ab46df269f17a449878fc01f")
last = json.loads(previous.read_text())["after"]
assert len(last)==136 and all(after.get(n)==v for n,v in last.items())
assert after.keys()-last.keys()=={"scipy.fft._duccfft.pyduccfft"}
assert all(after.get(k) == v for k,v in before.items())
assert after.keys()-before.keys() == {k.replace("/",".") for k in extra}
(OUT/"registration.json").write_text(json.dumps({"before":before,"after":after},indent=2)+"\n")
print("Registration check: all 133 mapping+init symbols preserved, exact original 133 plus prior three and one new FFT registration; original uarray was already present",flush=True)

original = (D/"build.log").read_text().splitlines()
compile_args, = [shlex.split(s) for s in original if "-c ../../Modules/inittab.c -o Modules/inittab.o" in s]
link_args, = [shlex.split(s) for s in original if "-o python.wasm Programs/python.o" in s]
assert compile_args[0]==link_args[0]==str(SDK/"clang")
assert "-Wl,--max-memory=100663296" in link_args and "-Wl,--initial-memory=41943040" in link_args
assert not any(x in " ".join(link_args) for x in ("--allow-undefined","--noinhibit-exec"))
archives = [Path(x) for x in link_args if x.startswith(str(B)+"/") and x.endswith(".a")]
assert len(archives)==158 and len(set(archives))==157
assert archives.count(B/"zlib-wasi/lib/libz.a")==2
addfiles = [p for p,_ in paths]+[lib]
# Compare newly reachable weak symbols against the established union of reviewed patterns.
weak = [sys.executable,"-B",S/"scripts/weak_duplicates.py","archives",SDK/"llvm-nm",SDK/"llvm-cxxfilt"]
allow = D/"weak-allow-union.txt"
first = run([*weak,allow,*archives,*addfiles],"weak-initial.log",95,allowed=(0,1))
if first.returncode:
    lines=first.stdout.splitlines()
    if not re.fullmatch(r"weak duplicates: \d+ archives, \d+ weak names, 0 unreviewed, [1-9]\d* stale patterns",lines[-1]):
        print(first.stdout[-6500:],flush=True); raise SystemExit("weak-duplicate gate failed; not relaxed")
    prefix=f"ERROR: {allow}: "
    ending=" allows no weak definition of this link"
    stale={ast.literal_eval(s[len(prefix):-len(ending)]) for s in lines[:-1] if s.startswith(prefix) and s.endswith(ending)}
    assert stale and len(stale)==len(lines)-1
    effective=OUT/"weak-effective.txt"
    effective.write_text("\n".join(dict.fromkeys(s for s in allow.read_text().splitlines() if s.split("#",1)[0].strip() not in stale))+"\n")
    final=run([*weak,effective,*archives,*addfiles],"weak-final.log",95)
else:
    final=first
    (OUT/"weak-final.log").write_text(final.stdout)
print(final.stdout.strip(),flush=True)

replace = {"../../Modules/inittab.c":str(OUT/"inittab.c"),"Modules/inittab.o":str(OUT/"inittab.o")}
compile_args=[replace.get(a,a) for a in compile_args]+[f"-ffile-prefix-map={OUT}=/lx-linprog-offline"]
run(compile_args,"compile.log",30,cwd=W)
link_args[link_args.index("-o")+1] = str(OUT/"unmetered.wasm")
link_args[link_args.index("Modules/inittab.o")] = str(OUT/"inittab.o")
libs_pos=link_args.index("-lc++")
link_args[libs_pos:libs_pos]=[str(p) for p in addfiles]
link_args += ["-Wl,--fatal-warnings","-Wl,-Map="+str(OUT/"link.map")]
(OUT/"commands.json").write_text(json.dumps({"compile":compile_args,"link":link_args},indent=2)+"\n")
link=run(link_args,"native-link.log",80,cwd=W)
assert not re.search(r"signature mismatch|duplicate symbol|undefined symbol",link.stdout,re.I)
m=(OUT/"link.map").read_text(errors="strict")
assert all(re.search(rf"(?<!\w)PyInit_{n}(?!\w)",m) for n in ("_core","_highs_options","_bglu_dense","pyduccfft","_uarray"))
assert "Highs" in m
print("Static native link passed; JIT execution still forbidden until original meter applied",flush=True)
(OUT/"native-link-evidence.json").write_text(json.dumps({
    "baseline_registered":len(before),"previous_highs_registered":len(last),"candidate_registered":len(after),
    "unmetered_bytes":(OUT/"unmetered.wasm").stat().st_size,
    "unmetered_sha256":sha(OUT/"unmetered.wasm"),"new_archives":extra,
    "libhighs_members":len(members),"preserved":sorted(before),"added":sorted(after.keys()-before.keys()),
},sort_keys=True,indent=2)+"\n")
