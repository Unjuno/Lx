"""Prepare append-only SciPy stats candidate inputs. No relink or guest execution."""
import argparse,bisect,gzip,hashlib,io,json,os,re,shutil,subprocess,tarfile,zipfile
from pathlib import Path,PurePosixPath

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("preflight",type=Path)
p.add_argument("legacy_runtime",type=Path)
p.add_argument("baseline_build",type=Path)
p.add_argument("verified_native_json",type=Path)
p.add_argument("new_output",type=Path)
a=p.parse_args()
r=a.preflight.resolve(strict=True); legacy=a.legacy_runtime.resolve(strict=True); provenance=a.baseline_build.resolve(strict=True)
b=r/"upstream-src/build"; sdk=b/"tools/wasi-sdk-34.0-x86_64-linux/bin"; meson=b/"scipy-build"
src=r/"upstream-src/downloads/scipy-1.18.1.tar.gz"; out=a.new_output
sha=lambda x:hashlib.sha256(x).hexdigest()
def read(path,cap):
    assert path.is_file() and not path.is_symlink(),path
    size=path.stat().st_size
    assert 0<=size<=cap,path
    with path.open("rb") as f: v=f.read(size+1)
    assert len(v)==size
    return v
def pin(path,h,cap):
    v=read(path,cap);assert sha(v)==h,path
    return v
def create(path,content):
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open("xb") as f:f.write(content)
def exe(tool,args,cwd=None):
    return subprocess.check_output([str(sdk/tool),*map(str,args)],cwd=cwd,stderr=subprocess.PIPE,
       env={"LC_ALL":"C","PATH":os.defpath},text=True,timeout=25)
def uleb(data,i,signed=False):
    n=s=0
    for _ in range(5):
        b=data[i];i+=1;n|=(b&127)<<s;s+=7
        if not b&128:return (n-(1<<s) if signed and b&64 else n),i
    raise ValueError(i)
def registry_from_wasm(raw,known):
    """Check the known constructor's static append calls, not run WASI."""
    assert raw[:8]==b"\0asm\x01\0\0\0"
    i=8;sections={}
    while i<len(raw):
        sid=raw[i];size,i=uleb(raw,i+1)
        assert sid not in sections and i+size<=len(raw)
        if sid in (10,11):sections[sid]=raw[i:i+size]
        i+=size
    data=sections[11];count,i=uleb(data,0);segments=[]
    for _ in range(count):
        flag,i=uleb(data,i)
        if flag==2:
            ix,i=uleb(data,i);assert ix==0
        if flag in (0,2):
            assert data[i]==65
            off,i=uleb(data,i+1,True)
            assert data[i]==11;i+=1
        else:
            assert flag==1
            off=None
        size,i=uleb(data,i)
        if off is not None:segments.append((off,off+size,data[i:i+size]))
        i+=size
    assert i==len(data)
    segments.sort()
    assert all(v[1]<=w[0] for v,w in zip(segments,segments[1:]))
    starts=[x[0] for x in segments]
    def cname(off):
        k=bisect.bisect_right(starts,off)-1
        if k<0:return b""
        s,e,blob=segments[k]
        if off>=e:return b""
        j=off-s;z=blob.find(b"\0",j,min(len(blob),j+169))
        return blob[j:z] if z>=0 else b""
    code=sections[10];count,i=uleb(code,0)
    assert count>1
    pattern=rb'\x41[\x80-\xff]{0,4}[\x00-\x7f]\x41[\x80-\xff]{0,4}[\x00-\x7f]\x10[\x80-\xff]{0,4}[\x00-\x7f]'
    matches=[]; highest=[]
    for func in range(count):
        size,i=uleb(code,i);code_body=code[i:i+size];i+=size
        if size<len(known)*6:continue
        grouped={}
        for match in re.finditer(pattern,code_body):
            pair=match.group()
            addr,j=uleb(pair,1,True);slot,j=uleb(pair,j+1,True);target,j=uleb(pair,j+1)
            name=cname(addr)
            if re.fullmatch(rb"(?:[A-Za-z_]\w*\.)+[A-Za-z_]\w*",name):
                grouped.setdefault(target,[]).append((name.decode("ascii"),slot))
        for target, rows in grouped.items():
            names=[n for n,_ in rows]
            if names==known:matches.append(rows)
            if len(rows)>15:highest.append((len(rows),len(set(names).intersection(known)),func,target))
    assert i==len(code)
    assert len(matches)==1 and len({slot for _,slot in matches[0]})==len(known),sorted(highest,reverse=True)[:5]
    return matches[0]


inittab_path=provenance/"inittab.c"
baseline_c=pin(inittab_path,"b0c2b64df03771bae25d6bb464e70226a788e9e1546c1b48d891b97cc8aa2cb9",128*1024).decode()
config=pin(b/"Python-3.15.2/cross-build/wasm32-wasip1/Modules/config.c",
 "a57b52e557edd104ed56c313005fe380906ebc265a6437c85015a16f8974fd30",128*1024).decode()
find_calls=lambda s:re.findall(r'PyImport_AppendInittab\("([A-Za-z0-9_.]+)", ctx_(\d+)\)',s)
old=find_calls(baseline_c)
assert len(old)==137 and [int(n) for _,n in old]==list(range(137))
wrapper_pattern=(r'static PyObject \*ctx_(\d+)\(void\)\n\{\n'
 r'    const char \*old = _PyImport_SwapPackageContext\("([A-Za-z0-9_.]+)"\);\n'
 r'    PyObject \*m = (PyInit_\w+)\(\);\n')
old_wrappers=re.findall(wrapper_pattern,baseline_c)
assert [(name,index) for index,name,_ in old_wrappers]==old
support=json.loads(pin(legacy/"registration.json","b92615e247f97b111d5ec3ba847c9be006b86f67f7a8e4437dbcfb808e2373fb",64*1024))
assert list(support["after"].items())==[(name,init.removeprefix("PyInit_")) for _,name,init in old_wrappers]
preserve={"scipy.fft._duccfft.pyduccfft","scipy.optimize._bglu_dense","scipy.optimize._highspy._core","scipy.optimize._highspy._highs_options"}
assert set(support["after"])-set(support["before"])==preserve
body_wasm=gzip.decompress(pin(legacy/"lx-highs-fft-57725f4d.wasm.gz",
 "bcfabf7a203dcbceb54b05764e6a9519470b60cbb84ddc6edd2153c60234bb0c",16*1024*1024))
assert len(body_wasm)==59621439 and sha(body_wasm)=="57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7"
observed=registry_from_wasm(body_wasm,[name for name,_ in old])

native=json.loads(read(a.verified_native_json,64*1024))
for tool,h in native["sdk_tools_sha256"].items():
    assert tool in ("llvm-ar","llvm-nm")
    pin(sdk/tool,h,64*1024*1024)
assert len(native["extensions"])==11
stats_native={name:item for name,item in native["extensions"].items() if name.startswith("scipy.stats.")}
assert len(stats_native)==9 and set(native["extensions"])-set(stats_native)=={n for n in preserve if "._highspy." in n}
native_members={}
for dotted,item in sorted(stats_native.items()):
    assert re.fullmatch(r"(scipy\.stats\.[\w.]+|scipy\.optimize\._highspy\.[\w.]+)",dotted)
    path=dotted.replace(".","/")+".cpython-315-wasm32-wasi.so"
    assert item["path"]==path and re.fullmatch(r"PyInit_\w+",item["initializer"])
    payload=pin(meson/path,item["sha256"],16*1024*1024)
    assert len(payload)==item["bytes"] and payload.startswith(b"!<arch>\n")
    assert any(l.split()[-2:]==["T",item["initializer"]] for l in exe("llvm-nm",["--defined-only",meson/path]).splitlines())
    native_members[path]=payload
# Linker sidecar for official levyst needs this original support archive.
lev_rel=PurePosixPath("scipy/stats/_levy_stable/lib_levyst.a")
lev=meson/lev_rel
lev_raw=pin(lev,"5c96800c0d1722a9be600b71468484e060a159192f269b86509dbbf478a5985a",1024*1024)
assert lev_raw.startswith(b"!<thin>\n")
lev_child="lib_levyst.a.p/c_src_levyst.c.o"
assert exe("llvm-ar",["t",lev.name],cwd=lev.parent).splitlines()==[lev_child]
lev_obj=(lev_rel.parent/lev_child).as_posix()
lev_object=pin(meson/lev_obj,"24e5362b3ed713983bcd89e7a308141c9ab687a5755d89225559e8061078bfb8",4*1024*1024)
assert lev_object.startswith(b"\0asm")
native_members[lev_rel.as_posix()]=lev_raw
native_members[lev_obj]=lev_object

new=[(name,str(len(old)+idx),info["initializer"]) for idx,(name,info) in enumerate(sorted(stats_native.items()))]
old_names={n for n,_ in old}
old_symbols=set(re.findall(r"\bPyInit_\w+(?=\()",baseline_c))|set(re.findall(r"\bPyInit_\w+(?=\()",config))
assert len({i for _,_,i in new})==9 and not old_names.intersection(n for n,_,_ in new)
assert not old_symbols.intersection(i for _,_,i in new)
decls="".join(f"extern PyObject *{symbol}(void);\n" for _,_,symbol in new)
wrappers="".join(f'static PyObject *ctx_{ordinal}(void)\n{{\n'
 f'    const char *old = _PyImport_SwapPackageContext("{name}");\n'
 f'    PyObject *m = {symbol}();\n    _PyImport_SwapPackageContext(old);\n    return m;\n}}\n\n'
 for name,ordinal,symbol in new)
calls="".join(f'    if (PyImport_AppendInittab("{name}", ctx_{ordinal}) != 0)\n'
 '        Py_FatalError("LX could not register staged SciPy extension");\n' for name,ordinal,_ in new)
marker="/* Each init function runs inside the package context of its dotted name. */"
assert baseline_c.count(marker)==baseline_c.count("static int registered = 0;")==1 and baseline_c.endswith("}\n")
candidate=baseline_c.replace(marker,decls+marker,1).replace("static int registered = 0;",wrappers+"static int registered = 0;",1)
candidate=candidate[:-2]+calls+candidate[-2:]
assert candidate.replace(decls,"",1).replace(wrappers,"",1).replace(calls,"",1)==baseline_c
assert find_calls(candidate)==old+[(name,index) for name,index,_ in new]
assert re.findall(wrapper_pattern,candidate)==old_wrappers+[(n,name,init) for name,n,init in new]

archive=gzip.decompress(pin(legacy/"lx-highs-fft-0de7855f.zip.gz","b4ae65c80a80c7bf134a2a473f6c93770dfb749b4f7e0c4fd23369e313191471",32*1024*1024))
assert len(archive)==17167873 and sha(archive)=="0de7855f5eee7fd9ea4c7bdefccd970d0a3b60b53079126ffdcfaf61b81a752d"
sdist=pin(src,"52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307",32*1024*1024)
optim={"_milp.py","_constraints.py","_linprog_highs.py","_highspy/__init__.py","_highspy/_highs_wrapper.py",
 "elementwise.py","_elementwise.py","_bracket.py","_chandrupatla.py"}
explicit={"scipy/optimize/"+n for n in optim}|{"scipy/spatial/distance.py","scipy/stats/_sobol_direction_numbers.npz"}
upstream={}
prefix="scipy-1.18.1/"
with tarfile.open(fileobj=io.BytesIO(sdist),mode="r:gz") as t:
    for item in t:
        if not item.name.startswith(prefix):continue
        n=item.name.removeprefix(prefix)
        s=PurePosixPath(n)
        is_stats=n.startswith("scipy/stats/") and s.suffix==".py" and "tests" not in s.parts
        if not is_stats and n not in explicit:continue
        assert n not in upstream and not s.is_absolute() and ".." not in s.parts and item.isfile()
        assert 0<=item.size<=1024*1024
        f=t.extractfile(item);assert f is not None
        with f: payload=f.read(item.size+1)
        assert len(payload)==item.size
        upstream[n]=payload
assert explicit.issubset(upstream)
assert sum(n.startswith("scipy/stats/") and n.endswith(".py") for n in upstream)==65
assert sha(upstream["scipy/stats/_sobol_direction_numbers.npz"])=="4859931147d42ce465b8605cb277f957d98b839d03194fdf06579357906d193b"
assert sha(upstream["scipy/spatial/distance.py"])=="e0cd0871d483a355eaf656ee0849e6579af45f579f33ec4ca326df2626b3f196"
extra={"scipy/spatial/__init__.py":b'\"\"\"L1 SciPy spatial subset: the upstream cKDTree only.\"\"\"\nfrom ._ckdtree import cKDTree\n__all__ = ["cKDTree"]\n'}
replace="scipy/optimize/__init__.py"
append=(b"\n# Keep established lazy linprog intact; add the genuine SciPy exports lazily.\n"
 b"_previous_lx_optimize_getattr = __getattr__\n"
 b"__all__ += ('Bounds', 'LinearConstraint', 'milp')\n\n"
 b"def __getattr__(name):\n"
 b"    if name == 'milp':\n"
 b"        from ._milp import milp\n"
 b"        globals()[name] = milp\n"
 b"        return milp\n"
 b"    if name in ('Bounds', 'LinearConstraint'):\n"
 b"        from . import _constraints\n"
 b"        value = getattr(_constraints, name)\n"
 b"        globals()[name] = value\n"
 b"        return value\n"
 b"    return _previous_lx_optimize_getattr(name)\n")

buf=io.BytesIO()
def install(z,name,raw):
    info=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
    z.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
with zipfile.ZipFile(io.BytesIO(archive)) as oldzip,zipfile.ZipFile(buf,"w",allowZip64=False) as newzip:
    names=oldzip.namelist()
    assert len(names)==len(set(names))==2686 and replace in names
    assert sha(oldzip.read("scipy/fft/__init__.py"))=="179e9c790cd3099e4c110146ea8924cb613cf3cc7288111571aaa61ac56e0a6a"
    overlap=set(names)&(set(upstream)|set(extra))
    assert all(oldzip.read(name)==(upstream|extra)[name] for name in overlap),sorted(overlap)
    for info in oldzip.infolist():
        body=oldzip.read(info.filename)
        if info.filename==replace:
            assert sha(body)=="1ab2e97eb51e00fdea16bb78de3d2eae97124a3f00404536beeea6f45b109f6c"
            assert b'if name == "linprog":' in body and b"OptimizeWarning" in body and b"milp" not in body
            install(newzip,replace,body+append)
        else:
            newzip.writestr(info,body)
    for name,raw in sorted((upstream|extra).items()):
        if name not in overlap:install(newzip,name,raw)
assembled=buf.getvalue()
assert len(assembled)<32*1024*1024
with zipfile.ZipFile(io.BytesIO(archive)) as prev,zipfile.ZipFile(io.BytesIO(assembled)) as after:
    added=set(after.namelist())-set(prev.namelist())
    assert added==(set(upstream)|set(extra))-overlap and len(after.namelist())==len(prev.namelist())+len(added)
    assert all(after.read(n)==prev.read(n) for n in prev.namelist() if n!=replace)
    assert after.read(replace)==prev.read(replace)+append and after.testzip() is None

out.mkdir(exist_ok=False)
create(out/"candidate-inittab.c",candidate.encode())
create(out/"candidate-python315.zip",assembled)
for name,raw in native_members.items():create(out/"native"/name,raw)
staged_lev=out.resolve()/"native"/lev_rel
assert exe("llvm-ar",["t",staged_lev.name],cwd=staged_lev.parent).splitlines()==[lev_child]
assert sha(read(out/"native"/lev_obj,4*1024*1024))==sha(lev_object)

status={"scope":"staged_only_no_link_no_guest_no_release","wasm_baseline_sha256":sha(body_wasm),
 "baseline_constructor_entries":len(observed),"constructor_entries_unchanged":True,
 "baseline_registration_sha256":sha(json.dumps(observed,separators=(",",":")).encode()),
 "baseline_inittab_sha256":sha(baseline_c.encode()),"candidate_inittab_sha256":sha(candidate.encode()),
 "candidate_constructor_entries":len(find_calls(candidate)), "new_symbols":new,
 "python_zip":{"base_members":len(names),"preserved_unchanged":len(names)-1,"changed":[replace],
   "added":len(added),"exact_upstream_added_files":len(added&set(upstream)),"retained_identical_overlaps":sorted(overlap),"bytes":len(assembled),"sha256":sha(assembled)},
 "native":{"extension_archives_added":len(stats_native),"additional_thin_members":1,"no_highs_recopied":True,
           "baseline_highs_fft_preserved":sorted(preserve),"levyst_index_sha256":sha(lev_raw),"levyst_member_sha256":sha(lev_object),
           "staged_bytes":sum(map(len,native_members.values()))},
 "first_unmet_gate":"isolated whole-link with exact 137-profile argv, original HiGHS/FFT archives and nine stats archives; meter and verify ABI/order before any guest"}
create(out/"staged-evidence.json",(json.dumps(status,sort_keys=True,indent=2)+"\n").encode())
print(json.dumps(status,sort_keys=True))
