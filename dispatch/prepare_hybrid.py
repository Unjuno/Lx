"""Plan one closed pinned wheelhouse across L1's existing ZIP and directory slots.

No installation, network, uploads, dispatch or Site changes. Whole distributions
stay together. Explicitly require directory mounts for path-dependent packages.
A fit is a capacity result, never proof of runtime compatibility.
"""
import argparse
import json
from pathlib import Path
import shutil

from packaging.utils import canonicalize_name
from prepare_wheels import BASE, RESOURCES, MAX_ENTRIES, MAX_EXPANDED, MAX_ZIP, digest
from prepare_directory import (
    META, MAX_CONTAINER, MAX_HEADER, MAX_FILES, MAX_NODES, encode_directory, validate_paths,
)
from resolve_wheels import resolve, encode_zip, WASI_MARKERS, MAX_STATES

# Exact compact JSON representation used by encode_directory. A nonempty
# header is the empty header plus comma-separated file-row encodings.
EMPTY_HEADER = len(json.dumps({"schema": "lx.directory/v1", "files": []},
                              separators=(",", ":"), ensure_ascii=True).encode("ascii"))

def shape(group):
    name, files, meta, _ = group
    raw_zip = None
    if len(files) <= MAX_ENTRIES and all(p.endswith(BASE+RESOURCES) or META.fullmatch(p) for p in files):
        candidate = encode_zip(files)
        if len(candidate) <= MAX_ZIP:
            raw_zip = candidate
    # No native files or unknown resource types may reach this step.
    try:
        validate_paths(files)
        dir_ok = True
    except ValueError:
        dir_ok = False
    paths=set(files)
    dirs={"/".join(p.split("/")[:i]) for p in paths for i in range(1,len(p.split("/")))}
    row_cost=sum(len(json.dumps({"path": p, "bytes": len(b)}, separators=(",", ":"), ensure_ascii=True).encode("ascii"))+1
                 for p,b in files.items())
    return {"name":name,"files":files,"meta":meta,"zip":raw_zip,"dir_ok":dir_ok,
            "paths":paths,"dirs":dirs,"bytes":sum(map(len,files.values())),"rows":row_cost}

def arrange(groups, directory_required=()):
    required={canonicalize_name(x) for x in directory_required}
    shapes=[shape(g) for g in groups]
    if not required <= {s["name"] for s in shapes}:
        raise ValueError("required directory distribution not in additional closure")
    for s in shapes:
        s["forced"]=s["name"] in required or s["zip"] is None
        if s["forced"] and not s["dir_ok"]:
            raise ValueError("distribution cannot fit permitted mounts: "+s["name"])
    shapes.sort(key=lambda s:(not s["forced"],-s["bytes"],s["name"]))
    if not shapes:
        return [],0
    steps=0
    # A directory entry cost is exact; only the 1-byte trailing separator
    # correction is shared. ZIP costs sum excluding repeated 22-byte EOCD.
    def fit(use_directory):
        bins=[{"kind":"zip","items":[],"packed":22,"count":0,"expanded":0}
              for _ in range(2 if use_directory else 3)]
        if use_directory:
            bins.append({"kind":"directory","items":[],"rows":0,"paths":set(),"dirs":set(),"expanded":0})
        def search(i):
            nonlocal steps
            steps+=1
            if steps>MAX_STATES:
                raise ValueError("hybrid bundle packing search budget exceeded")
            if i==len(shapes): return True
            s=shapes[i]; seen=set()
            for j,b in enumerate(bins):
                if b["kind"]=="zip":
                    if s["forced"] or s["zip"] is None:continue
                    state=(b["packed"],b["count"],b["expanded"])
                    if state in seen:continue
                    seen.add(state)
                    packed=b["packed"]+len(s["zip"])-22
                    count=b["count"]+len(s["files"])
                    expanded=b["expanded"]+s["bytes"]
                    if packed>MAX_ZIP or count>MAX_ENTRIES or expanded>MAX_EXPANDED:continue
                    new={**b,"packed":packed,"count":count,"expanded":expanded}
                else:
                    if not s["dir_ok"]:continue
                    if b["paths"] & (s["dirs"]|s["paths"]) or b["dirs"] & s["paths"]:continue
                    paths=b["paths"]|s["paths"]; dirs=b["dirs"]|s["dirs"]
                    rows=b["rows"]+s["rows"]; expanded=b["expanded"]+s["bytes"]
                    header=EMPTY_HEADER+rows-1
                    if len(paths)>MAX_FILES or len(paths)+len(dirs)>MAX_NODES or header>MAX_HEADER or 12+header+expanded>MAX_CONTAINER:continue
                    new={**b,"paths":paths,"dirs":dirs,"rows":rows,"expanded":expanded}
                new["items"]=b["items"]+[s]; bins[j]=new
                if search(i+1):return True
                bins[j]=b
            return False
        return bins if search(0) else None
    bins=None
    if not any(s["forced"] for s in shapes):bins=fit(False)
    if bins is None:bins=fit(True)
    if bins is None:raise ValueError("closure cannot fit three ZIPs or one directory plus two ZIPs")
    return [b for b in bins if b["items"]],steps

def prepare(requirements,wheelhouse,output,base=None,directory_required=()):
    groups,base_used=resolve(requirements,wheelhouse,base,"directory")
    bins,steps=arrange(groups,directory_required)
    output=Path(output)
    plan={"schema":"lx.hybrid_dependency_plan/v1","profile":"hybrid","marker_environment":WASI_MARKERS,
          "requirements":sorted(requirements),"base_used":base_used,
          "directory_required":sorted({canonicalize_name(x) for x in directory_required}),
          "bundles":[],"inputs":{},"search_states":steps,"runtime_compatibility":"not_tested",
          "dependency_resolution":"closed_pinned_wheelhouse"}
    output.mkdir()
    try:
        for b in bins:
            files={p:data for s in b["items"] for p,data in s["files"].items()}
            kind=b["kind"]; raw=encode_zip(files) if kind=="zip" else encode_directory(files)
            # Reconcile actual output with the search's capacity calculations.
            predicted=b["packed"] if kind=="zip" else 12+EMPTY_HEADER+b["rows"]-1+b["expanded"]
            if len(raw)!=predicted:raise ValueError("hybrid bundle packing size mismatch")
            id_=digest(raw); filename=id_+(".zip" if kind=="zip" else ".lxdir")
            (output/filename).write_bytes(raw)
            record={"format":kind,"filename":filename,"dataset_id":id_,"bytes":len(raw),
                    "files":len(files),"expanded_bytes":sum(map(len,files.values())),
                    "packages":[s["meta"] for s in sorted(b["items"],key=lambda x:x["name"])]}
            plan["bundles"].append(record)
            if kind=="zip":plan["inputs"].setdefault("dependency_ids",[]).append(id_)
            else:plan["inputs"]["directory_dependency_id"]=id_
        (output/"plan.json").write_text(json.dumps(plan,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    except BaseException:
        shutil.rmtree(output)
        raise
    return plan

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--require",action="append",required=True)
    p.add_argument("--wheel",nargs=2,action="append",default=[],metavar=("SHA256","PATH"))
    p.add_argument("--base",type=Path)
    p.add_argument("--directory",action="append",default=[],help="require this distribution in the real-file directory mount")
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(prepare(a.require,a.wheel,a.output,json.loads(a.base.read_text()) if a.base else {},a.directory),indent=2,sort_keys=True))
