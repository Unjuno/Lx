"""Reproduce the narrow compatibility overlay on a verified mesolve binary/ZIP."""
from copy import copy
from hashlib import sha1,sha256
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

WASM="4e94f643108ba34ce178f537d92e162ce48127c73aeeed778060d236cffd33d8"
BASE_ZIP="dc00b9312f15f08785939a96e93e828e9ef24b7b1779159e980c07b8e11377d4"
MESOLVE_RECEIPT="c2673cced88de8d434fac66fed6f268d1da052b48efa82ba39ca04c12496cfd3"
MODEL_RECEIPT="24969dfac4e12aba4dfac2362132af3c3bb31752c27749fcda12081835e5c27f"
UPSTREAM="d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077"
ORIGINAL={
 "qutip/partial_transpose.py":"01fd5dfb68394ed2809f41ad490deeaf63f298e4",
 "qutip/entropy.py":"ba301e6f044a489e0bac1252eb4b0443faf07a2e",
}
INIT="qutip/__init__.py"
INSERT=b"from .partial_transpose import *\nfrom .entropy import *\n"

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def sha(p):
    return sha256(p.read_bytes()).hexdigest()

def blob(raw):
    return sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def build(base,source,mesolve,model,out):
    bx=base/"python315.zip"
    bm=base/"python315-metered.wasm"
    need(sha(bx)==BASE_ZIP and sha(bm)==WASM,"verified base differs")
    for p,h,v in ((mesolve,MESOLVE_RECEIPT,"open_system_public_mesolve_pass"),
                  (model,MODEL_RECEIPT,"data_model_wasi_pass")):
        need(sha(p)==h,"verified result differs")
        d=json.loads(p.read_bytes())
        run=d["out"] if v=="open_system_public_mesolve_pass" else d
        need(d["status"]==v and d["stop_observed"] and d["guest_calls"]==1
             and run["exit_code"]==0 and run["termination"] is None
             and d["wasm_sha256"]==WASM and d["zip_sha256"]==BASE_ZIP,"previous guest unresolved")
    extra={n:(source/Path(n).name).read_bytes() for n in ORIGINAL}
    need(all(blob(extra[n])==h for n,h in ORIGINAL.items()),"unmodified upstream source differs")
    for m in extra.values():
        compile(m,"<pinned upstream source>","exec")
    out.mkdir(mode=0o700)
    shutil.copyfile(bm,out/"python315-metered.wasm")
    need(sha(out/"python315-metered.wasm")==WASM,"WASM copy differs")
    with ZipFile(bx) as old:
        base_names=old.namelist()
        init=old.read(INIT)
        need(init.endswith(b"from .solver import *\n") and all(n not in base_names for n in extra),
             "unexpected import boundary")
        with ZipFile(out/"python315.zip","x") as new:
            for i in old.infolist():
                new.writestr(copy(i),init+INSERT if i.filename==INIT else old.read(i.filename))
            for name,contents in extra.items():
                zi=ZipInfo(name,(1980,1,1,0,0,0))
                zi.create_system=3
                zi.external_attr=0o100444<<16
                new.writestr(zi,contents,compress_type=ZIP_DEFLATED)
        with ZipFile(out/"python315.zip") as new:
            need(new.namelist()==base_names+list(extra),"unexpected archive members")
            need([n for n in base_names if old.read(n)!=new.read(n)]==[INIT],"existing member changed")
            need(all(blob(new.read(n))==h for n,h in ORIGINAL.items()),"upstream bytes changed")
    result={"status":"bipartite_archive_prepared","wasm_sha256":WASM,"previous_zip_sha256":BASE_ZIP,
            "zip_sha256":sha(out/"python315.zip"),"upstream_commit":UPSTREAM,"source_git_blobs":ORIGINAL,
            "previous_mesolve_terminal":MESOLVE_RECEIPT,"previous_json_model_terminal":MODEL_RECEIPT,
            "changed_member":INIT,"built_or_linked":False,"guest_executed":False,
            "memory_max_mib":96,"imports":42,"fuel_cap":650_000_000}
    with (out/"bipartite-overlay-preflight.json").open("x") as f:
        json.dump(result,f,sort_keys=True,indent=2);f.write("\n")
    print(json.dumps(result,sort_keys=True))

if __name__=="__main__":
    build(*(Path(n).resolve() for n in sys.argv[1:]))
