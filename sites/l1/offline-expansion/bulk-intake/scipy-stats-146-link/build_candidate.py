"""Use the immutable 137-profile link argv without touching any old build inputs."""
import argparse,hashlib,json,os,re,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("phase",choices=("gate","link"))
p.add_argument("preflight",type=Path)
p.add_argument("baseline_build",type=Path)
p.add_argument("verified_stage",type=Path)
p.add_argument("output",type=Path)
a=p.parse_args()
P,O,S,N=[x.resolve(strict=True) for x in (a.preflight,a.baseline_build,a.verified_stage,a.output)]
source=P/"upstream-src"; B=source/"build"; SDK=B/"tools/wasi-sdk-34.0-x86_64-linux/bin"
W=B/"Python-3.15.2/cross-build/wasm32-wasip1"; L=B/"l1-sklearn-tree-link"
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def pin(p,h):
    assert sha(p)==h,p
    return p
def put(path,value):
    with path.open("x") as f:
        json.dump(value,f,sort_keys=True,indent=2);f.write("\n")
env={"PATH":os.defpath,"LC_ALL":"C","TMPDIR":str(N),"PYTHONDONTWRITEBYTECODE":"1"}
def run(argv,log,timeout,cwd=N):
    with (N/log).open("x") as f:
        q=subprocess.run([str(x) for x in argv],cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,
                         check=False,timeout=timeout)
    if q.returncode:
        print((N/log).read_text()[-5000:],flush=True)
        raise RuntimeError(f"{log} gate failed ({q.returncode})")
    return (N/log).read_text()
cmd=json.loads(pin(O/"commands.json","581e73d4ec511dc04d0cefcc999967a40eced6b23bcd36addae29bbc8acddf9c").read_bytes())
baseline=json.loads(pin(O/"registration.json","b92615e247f97b111d5ec3ba847c9be006b86f67f7a8e4437dbcfb808e2373fb").read_bytes())
C=pin(S/"candidate-inittab.c","7ed6d27ebcba673218ec86ff64573768462befde1adf177775883340fa5101d2")
pin(S/"candidate-python315.zip","b4cb0875ee81b9d10a10eadd995f8ac07b613f2fa79b7a65f2882d80eb57f7ba")
stage=json.loads((S/"staged-evidence.json").read_bytes())
names=re.findall(r'PyImport_AppendInittab\("([\w.]+)", ctx_(\d+)\)',C.read_text())
assert len(names)==146 and [name for name,_ in names[:137]]==list(baseline["after"])
assert [name for name,_ in names[137:]]==[n for n,_,_ in stage["new_symbols"]]
before=cmd["link"]
assert len(before)==438 and before[0]==str(SDK/"clang")
assert before[1:7]==["-z","stack-size=16777216","-Wl,--stack-first","-Wl,--initial-memory=41943040","-fwasm-exceptions","-Wl,--max-memory=100663296"]
assert not any("--allow-undefined" in x or "--noinhibit-exec" in x for x in before)
old_inittab=str(O/"inittab.o")
assert before.count(old_inittab)==1 and before.count("-lc++")==1
pin((SDK/"clang").resolve(strict=True),"061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea")
pin(W/"Modules/config.c","a57b52e557edd104ed56c313005fe380906ebc265a6437c85015a16f8974fd30")
pin(L/"weak-allow-union.txt","67c2536259dfe7321602bb3b081b89c39e3e275c5772c6afcee5928bc2851c3f")
pin(source/"scripts/weak_duplicates.py","11248f9e5ee9b28fd3bf323975e5233ecd48b747c67aa947937fead7b4cc6dd7")
pin(SDK/"llvm-nm","54cfa94e7cbf1e4c13b7be58c4df63c7d1981f69898187f9e289e44ce8f135f0")
new_native=[]
for name,_,_ in stage["new_symbols"]:
    path=S/"native"/(name.replace(".","/")+".cpython-315-wasm32-wasi.so")
    new_native.append(path)
lev=pin(S/"native/scipy/stats/_levy_stable/lib_levyst.a","5c96800c0d1722a9be600b71468484e060a159192f269b86509dbbf478a5985a")
lev_obj=pin(lev.parent/"lib_levyst.a.p/c_src_levyst.c.o","24e5362b3ed713983bcd89e7a308141c9ab687a5755d89225559e8061078bfb8")
adds=[*new_native,lev]
assert len(adds)==10 and not set(map(str,adds)).intersection(before)
old_libs=[Path(x) for x in before if x.startswith(str(B)+"/") and x.endswith((".a",".so"))]
assert len(old_libs)==163
high=next(p for p in old_libs if p.name=="libhighs.a")
pin(high,"60514d2b58c512c4695635df7c4711fd2de5d6041c7dda1f0e430bef9d109a9a")
high_manifest=json.loads(pin(O/"libhighs.members.sha256.json","e9ae4982c25b16d8bbaff23f53606644af1b818770e73f6e818d080104d5fb41").read_bytes())
assert len(high_manifest)==176
for n,h in high_manifest.items():
    q=(high.parent/n).resolve(strict=True)
    assert q.parent==high.parent/"libhighs.a.p"
    pin(q,h)

inputs={}
for tok in before[9:]:
    if tok.startswith("-") or tok==old_inittab:continue
    path=Path(tok)
    if not path.is_absolute():path=W/path
    assert path.is_file(),tok
    inputs[tok]=sha(path)
for tok in adds+[lev_obj]:
    inputs[str(tok)]=sha(tok)
identity=hashlib.sha256(json.dumps(inputs,sort_keys=True,separators=(",",":")).encode()).hexdigest()
argv=list(before)
argv[8]=str(N/"candidate-unmetered.wasm")
argv[argv.index(old_inittab)]=str(N/"candidate-inittab.o")
i=argv.index("-lc++")
argv[i:i]=[str(path) for path in adds]
assert sum(x.startswith("-Wl,-Map=") for x in argv)==1
argv=[("-Wl,-Map="+str(N/"candidate.link.map")) if x.startswith("-Wl,-Map=") else x for x in argv]
assert len(argv)==len(before)+10 and "-Wl,--fatal-warnings" in argv
cargv=[str(C) if x==str(O/"inittab.c") else str(N/"candidate-inittab.o") if x==str(O/"inittab.o")
       else "-ffile-prefix-map="+str(S)+"=/lx-scipy-stats-offline" if x.startswith("-ffile-prefix-map=") else x for x in cmd["compile"]]
assert cargv.count(str(C))==cargv.count(str(N/"candidate-inittab.o"))==1
if a.phase=="gate":
    put(N/"commands.json",{"compile":cargv,"link":argv})
    put(N/"link-inputs.json",inputs)
    weak=run([sys.executable,"-I","-B",source/"scripts/weak_duplicates.py","archives",SDK/"llvm-nm",SDK/"llvm-cxxfilt",
       L/"weak-allow-union.txt",*old_libs,*adds],"weak-gate.log",150)
    assert re.fullmatch(r"weak duplicates: 173 archives, \d+ weak names, 0 unreviewed, 0 stale patterns",weak.strip()),weak
    compile_log=run(cargv,"compile.log",40,cwd=W)
    assert not compile_log.strip(),compile_log
    receipt={"baseline_entries":137,"candidate_entries":146,"archive_gate":weak.strip(),
      "compiled_inittab_sha256":sha(N/"candidate-inittab.o"),"link_input_manifest_sha256":identity,
      "input_files":len(inputs),"no_guest":True}
    put(N/"gate.json",receipt); print(json.dumps(receipt,sort_keys=True))
else:
    receipt=json.loads((N/"gate.json").read_bytes())
    assert receipt["baseline_entries"]==137 and receipt["candidate_entries"]==146
    assert receipt["link_input_manifest_sha256"]==identity and receipt["compiled_inittab_sha256"]==sha(N/"candidate-inittab.o")
    assert json.loads((N/"commands.json").read_bytes())=={"compile":cargv,"link":argv}
    linklog=run(argv,"link.log",120,cwd=W)
    assert not re.search(r"signature mismatch|duplicate symbol|undefined symbol",linklog,re.I)
    m=(N/"candidate.link.map").read_text()
    symbols={x[2] for x in stage["new_symbols"]}|{"PyInit__core","PyInit__highs_options","PyInit__bglu_dense","PyInit_pyduccfft"}
    assert all(re.search(r"(?<!\w)"+re.escape(name)+r"(?!\w)",m) for name in symbols)
    for tok,h in inputs.items():
        path=Path(tok)
        assert sha(path if path.is_absolute() else W/path)==h
    raw=N/"candidate-unmetered.wasm"
    r={"unmetered_sha256":sha(raw),"unmetered_bytes":raw.stat().st_size,"verified_init_symbols":sorted(symbols),
      "resource_flags":argv[1:7],"previous_inputs_unchanged":True,"no_guest":True}
    put(N/"link.json",r); print(json.dumps(r,sort_keys=True))
