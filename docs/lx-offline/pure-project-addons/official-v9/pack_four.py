"""Project the four official v9 wheels into the exact previously accepted read-only Projects."""
from __future__ import annotations

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
import os
from pathlib import Path
import time
from urllib.request import build_opener
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent
BASE="7512f52ef211b3ac7c3760ee72ce684449a7c1b1"
BRANCH="refs/heads/lx-v9-four-official-20261221"
OPEN=1797783271
END=1797822000
EXPECTED_COMMON="c7852f7b8ca0a9473ae1f3ba0cb9e96b06c6726b848213a87cc31bf6fe57667d"
EXPECTED_LOCK="5fb0e61dce16e1520b5226494bec1ad5b253ec9e3c3963d789e84e9a8f0d620f"
ALLOWED={
 "dotenv-experiment-overlay":("python-dotenv",9),
 "multimethod-science-dispatch-v2":("multimethod",6),
 "svgelements-document-affine":("svgelements",6),
 "webcolors-css3-palette":("webcolors",9),
}

def pack_common(path):
    if sha256(path.read_bytes()).hexdigest()!=EXPECTED_COMMON:
        raise ValueError("existing common wheel gate differs")
    spec=spec_from_file_location("lx_v9_pinned_public_pack_gate",path)
    base=module_from_spec(spec)
    spec.loader.exec_module(base)
    return base

def stage(base, wheel_dir, ci):
    lockraw=base.read(HERE/"wheel-lock.json",64*1024)
    base.need(sha256(lockraw).hexdigest()==EXPECTED_LOCK,"v9 frozen lock differs")
    lock=json.loads(lockraw)
    base.need(lock["schema"]=="lx.v9.official-four-lock/v1" and lock["expected_base"]==BASE and
              lock["protected_BC_packer_sha256"]==EXPECTED_COMMON,"wrong v9 lock")
    wheels,profiles=lock["sources"],lock["profiles"]
    base.need(set(profiles)==set(ALLOWED) and {asset for asset,_ in ALLOWED.values()}==set(wheels),
              "exact four cases and releases only")
    wanted={v["file"] for v in wheels.values()}
    base.need(len(wanted)==4 and all(v["bytes"]<=256*1024 for v in wheels.values()) and
              sum(v["bytes"] for v in wheels.values())==185630<=1024*1024,"v9 source budget")
    if ci:
        base.BRANCH=BRANCH
        base.BASE=BASE
        event=json.loads(base.read(Path(os.environ["GITHUB_EVENT_PATH"]),512*1024))
        now=int(time.time())
        base.need(base.active_run(os.environ,event) and OPEN<=now and now+2520<=END,"not one authorized v9 CI")
        opener=build_opener(base.NoRedirect())
    else:
        base.need({n.name for n in wheel_dir.iterdir()}==wanted,"exact local wheel set only")
    verified={}
    for key,pin in sorted(wheels.items()):
        raw=(base.download(opener,pin) if ci else
             base.bound(base.read(wheel_dir/pin["file"],pin["bytes"]),pin["bytes"],pin["sha256"]))
        verified[key]=base.selected_wheel(raw,pin)
    result={}
    for name in sorted(profiles):
        cfg=profiles[name]
        key,level=ALLOWED[name]
        base.need(cfg["wheel"]==key and cfg["compression_level"]==level,"wrong single library or level")
        candidates=HERE/"cases"/name
        src={}
        for n in ("guest.py","verify.py"):
            size,digest=cfg["source"][n]
            data=base.bound(base.read(candidates/n,size),size,digest)
            compile(data,n,"exec")
            src[n]=data
        entries=dict(verified[key])
        base.need(set(cfg["inputs"]) in (set(),{"input.json"}) and
                  not set(cfg["inputs"])&entries.keys(),"unexpected authored Project input")
        for n,(size,digest) in cfg["inputs"].items():
            entries[n]=base.bound(base.read(candidates/n,size),size,digest)
        if cfg["embed_guest"]:
            base.need("guest.py" not in entries,"wheel has a guest entry")
            entries["guest.py"]=src["guest.py"]
        base.need(0<len(entries)==cfg["entries"]<=128 and sum(map(len,entries.values()))<=2*1024*1024,
                  "regular Project bounds")
        memory=BytesIO()
        with ZipFile(memory,"w",compression=ZIP_DEFLATED,compresslevel=level) as z:
            for path,data in sorted(entries.items()):
                info=ZipInfo(path)
                info.create_system=3
                info.external_attr=0o100644<<16
                info.compress_type=ZIP_DEFLATED
                z.writestr(info,data,compresslevel=level)
        size,digest=cfg["project"]
        raw=base.bound(memory.getvalue(),size,digest)
        base.need(size<=256*1024,"normal Project capacity")
        with ZipFile(BytesIO(raw)) as z:
            base.need(z.testzip() is None and {n:z.read(n) for n in z.namelist()}==entries,"Project round-trip")
        manifest={"schema":"lx.pure-port.v1","case":name,"files":{**cfg["source"],"project.zip":cfg["project"]},
                  "material":{"provenance":"official-fixed-wheel-body-RECORD-and-exact-Project",
                              "distribution":wheels[key]["distribution"],"version":wheels[key]["version"],
                              "wheel_bytes":wheels[key]["bytes"],"wheel_sha256":wheels[key]["sha256"]}}
        receipt=(json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()
        result[name]={"project.zip":raw,"case.json":receipt,**src}
    return result

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("output",type=Path)
    a.add_argument("--pinned-common",type=Path,default=HERE.parent/"pack_public.py")
    sources=a.add_mutually_exclusive_group(required=True)
    sources.add_argument("--wheels",type=Path)
    sources.add_argument("--ci-official-wheels",action="store_true")
    cfg=a.parse_args()
    os.umask(0o077)
    base=pack_common(cfg.pinned_common)
    all_cases=stage(base,cfg.wheels,cfg.ci_official_wheels)
    cfg.output.mkdir(mode=0o700)
    for name,parts in all_cases.items():
        out=cfg.output/name
        out.mkdir(mode=0o700)
        for n,raw in parts.items():
            with (out/n).open("xb") as f:f.write(raw)
        print(json.dumps({"proof":"lx.v9.official-project/v1","case":name,
                          "project_bytes":len(parts["project.zip"]),
                          "project_sha256":sha256(parts["project.zip"]).hexdigest()},sort_keys=True))

if __name__=="__main__":
    main()
