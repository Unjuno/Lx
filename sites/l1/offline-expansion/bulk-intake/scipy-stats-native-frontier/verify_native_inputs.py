"""Pin retained wasm32 native build inputs; never link or execute a guest."""
import argparse, hashlib, json, os, subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("meson_build",type=Path)
p.add_argument("wasi_sdk_bin",type=Path)
a=p.parse_args()
root=a.meson_build.resolve(strict=True)
sdk=a.wasi_sdk_bin.resolve(strict=True)
sha=lambda x:hashlib.sha256(x).hexdigest()
def digest(path,cap=64*1024*1024):
    assert not path.is_symlink() and path.is_file()
    n=path.stat().st_size
    assert 0<n<=cap
    with path.open("rb") as f: raw=f.read(n+1)
    assert len(raw)==n
    return n,sha(raw),raw[:8]
def cmd(tool,args):
    return subprocess.check_output([str(sdk/tool),*map(str,args)],text=True,timeout=20,env={"PATH":os.defpath,"LC_ALL":"C"})
tools={"llvm-nm":"54cfa94e7cbf1e4c13b7be58c4df63c7d1981f69898187f9e289e44ce8f135f0",
       "llvm-ar":"aff24388a6589b45837cff1b50c7efaa203efa0e5f1e5f679b70b2d8feded9cf"}
for tool,h in tools.items():assert digest(sdk/tool)[1]==h
layout={
    "scipy.optimize._highspy._core":("scipy/optimize/_highspy/_core","PyInit__core"),
    "scipy.optimize._highspy._highs_options":("scipy/optimize/_highspy/_highs_options","PyInit__highs_options"),
    "scipy.stats._stats":("scipy/stats/_stats","PyInit__stats"),
    "scipy.stats._ansari_swilk_statistics":("scipy/stats/_ansari_swilk_statistics","PyInit__ansari_swilk_statistics"),
    "scipy.stats._biasedurn":("scipy/stats/_biasedurn","PyInit__biasedurn"),
    "scipy.stats._qmc_cy":("scipy/stats/_qmc_cy","PyInit__qmc_cy"),
    "scipy.stats._qmvnt_cy":("scipy/stats/_qmvnt_cy","PyInit__qmvnt_cy"),
    "scipy.stats._sobol":("scipy/stats/_sobol","PyInit__sobol"),
    "scipy.stats._rcont.rcont":("scipy/stats/_rcont/rcont","PyInit_rcont"),
    "scipy.stats._unuran.unuran_wrapper":("scipy/stats/_unuran/unuran_wrapper","PyInit_unuran_wrapper"),
    "scipy.stats._levy_stable.levyst":("scipy/stats/_levy_stable/levyst","PyInit_levyst"),
}
extensions={}
for name,(stem,init) in sorted(layout.items()):
    rel=stem+".cpython-315-wasm32-wasi.so"
    path=root/rel
    n,h,magic=digest(path)
    assert magic==b"!<arch>\n"
    symbols=cmd("llvm-nm",["--defined-only",path]).splitlines()
    assert any(line.split()[-2:]==["T",init] for line in symbols)
    extensions[name]={"path":rel,"bytes":n,"sha256":h,"initializer":init,"format":"static ar archive"}
thin=root/"scipy/optimize/_highspy/libhighs.a"
n,h,magic=digest(thin)
assert magic==b"!<thin>\n" and h=="60514d2b58c512c4695635df7c4711fd2de5d6041c7dda1f0e430bef9d109a9a"
entries=cmd("llvm-ar",["t",thin]).splitlines()
assert len(entries)==len(set(entries))==176
expected_parent=thin.parent/"libhighs.a.p"
rows=[]
objects_size=0
for entry in entries:
    path=Path(entry)
    if not path.is_absolute():path=(thin.parent/path)
    assert not path.is_symlink() and path.resolve(strict=True).parent==expected_parent
    rel=path.relative_to(root).as_posix()
    size,s,magic=digest(path,16*1024*1024)
    assert magic.startswith(b"\x00asm")
    objects_size+=size
    assert objects_size<=128*1024*1024
    rows.append([rel,size,s])
canonical=json.dumps(rows,separators=(",",":"),ensure_ascii=True).encode()
print(json.dumps({"scope":"native_build_inputs_not_executed","sdk_tools_sha256":tools,
    "extensions":extensions,"highs":{"thin_index_bytes":n,"thin_index_sha256":h,"objects":len(rows),
    "object_bytes":objects_size,"ordered_object_manifest_sha256":sha(canonical)}},sort_keys=True,indent=2))
