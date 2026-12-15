"""Plan one isolated additive _ppoly registration; no native execution."""
import difflib, hashlib, json, re, sys
from pathlib import Path
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
source=Path(sys.argv[1]).resolve()
p=Path(sys.argv[2]).resolve()
d=Path(sys.argv[3]).resolve()
spline=source/"metered-profile/profile.metered.wasm"
assert sha(spline)=="7ffd237b1f92c716c8e07a105c696747cf98e1a3870161f4444b63d27af07393"
prevFile=source/"isolated-link/link-plan.json"
assert sha(prevFile)=="1e52019418b2baf277eedf0e26e5abba802efb271bbb4786e761e7ac991cae47"
plan=json.loads(prevFile.read_text())
prev=Path(plan["compilation"][-3])
assert sha(prev)=="1db66caed4cc322407c7815847b972aa08d042789efea317c80066c3a08f968c"
old=prev.read_text()
name="scipy.interpolate._ppoly"
sym="PyInit__ppoly"
where=old.index("__attribute__")
prep=f'extern PyObject *{sym}(void);\nstatic PyObject *extra_2(void) {{\n    const char *old = _PyImport_SwapPackageContext("{name}");\n    PyObject *result = {sym}();\n    _PyImport_SwapPackageContext(old);\n    return result;\n}}\n'
new=old[:where]+prep+old[where:]
where=new.rindex("}")
new=new[:where]+f'    PyImport_AppendInittab("{name}", extra_2);\n'+new[where:]
scan=lambda t: dict(re.findall(r'PyImport_AppendInittab\("([^"]+)", (\w+)\)',t))
assert len(scan(old))==51 and sorted(scan(old))==plan["registrations"]
assert scan(new)==dict(scan(old),**{name:"extra_2"})
archive=p/"upstream-src/build/scipy-modules/scipy/interpolate/_ppoly.cpython-315-wasm32-wasi.so"
assert sha(archive)=="78788be7d0d71b78c95139a9e964c73a7bbe3666cd8522cac1ab9554fa8d1836"
assert Path(str(archive)+".deps").read_text().split()==["-lm"]
stage=d/"inittab.c"; newo=d/"inittab.o"
assert not d.exists()
d.mkdir()
stage.write_text(new)
delta="".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile="spline/inittab.c",tofile="ppoly/inittab.c"))
(d/"registration.diff").write_text(delta)
oldobj=Path(plan["compilation"][-1])
oldout=oldobj.parent/"profile.raw.wasm"
plan["compilation"]=[str({prev:stage,oldobj:newo}.get(Path(a),a)) for a in plan["compilation"]]
plan["link"]=[str({oldobj:newo,oldout:d/"profile.raw.wasm"}.get(Path(a),a)) for a in plan["link"]]
at=next(i for i,a in enumerate(plan["link"]) if "/interpolate/_fitpack.cpython-" in a)
plan["link"].insert(at+1,str(archive))
plan["registrations"]=sorted(scan(new))
plan["spline_predecessor_sha256"]=sha(spline)
plan["new_from_checked_spline"]={name:sym}
plan["file_sha256"].pop(str(prev))
plan["file_sha256"].update({str(stage):sha(stage),str(archive):sha(archive),
                          str(archive)+".deps":sha(Path(str(archive)+".deps"))})
(d/"link-plan.json").write_text(json.dumps(plan,indent=2)+"\n")
print("plan",sha(d/"link-plan.json"),"source",sha(stage),"diff",sha(d/"registration.diff"))
