#!/usr/bin/env python3
"""Synthetic-only source overlay tests. For an approved private manifest, use the standalone verifier."""
import argparse
import copy
import importlib.util
import json
import os
import tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("overlay",here.parent/"scripts"/"verify_source_overlay.py")
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
def enc(x):return (json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode()
def mk(root,rel,body,role,logical=None,mode="body",imports=None,literals=None):
    p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(body,encoding="utf-8");p.chmod(0o600)
    return {"role":role,"source":rel,"logical":logical or rel,"pin":v.pin(p.read_bytes()),"stamp":v.stamp(p.stat()),"verification":mode,"imports":imports or [],"literals":literals or []}
def attempt(root,m):
    raw=enc(m);return v.verify(str(root),raw,v.sha(raw))
def reject(name,fn,reason):
    try:fn()
    except (ValueError,OSError) as e:
        assert reason in str(e) or isinstance(e,OSError),(name,str(e));return name
    raise AssertionError("accepted invalid "+name)
def tests():
    failed=[]
    with tempfile.TemporaryDirectory(prefix="overlay-synthetic-",dir=here) as tmp:
        root=Path(tmp)
        helper=mk(root,"support/helper.mjs","export function helper(){return 1;}\n","helper","app/helper.mjs",literals=["export function helper"])
        worker=mk(root,"derivative/worker.mjs","import {helper} from './helper.mjs';\nexport function run(){return helper();}\n","worker","app/worker.mjs",imports=[{"specifier":"./helper.mjs","target":"helper","resolution":"logical"}],literals=["return helper()"])
        alias=copy.deepcopy(helper);alias.update(role="helper-alias",logical="other/helper.mjs")
        metadata=mk(root,"support/external.mjs","export const external=1;\n","external","external.mjs","prior-metadata")
        m={"schema":"lx.fixed-profile-source-overlay/v1","activation":False,"packId":None,"resultId":None,"roles":[worker,helper,alias,metadata]}
        pos=attempt(root,m);assert pos["source_roles"]==4 and pos["unique_sources"]==3 and pos["body_sources"]==2 and pos["direct_edges"]==1 and pos["deployment_ready"] is False
        def bad(name,mut,reason):
            x=copy.deepcopy(m);mut(x);failed.append(reject(name,lambda:attempt(root,x),reason))
        bad("activation denied",lambda x:x.__setitem__("activation",True),"source-only manifest identity")
        bad("final pack denied",lambda x:x.__setitem__("packId","a"*64),"source-only manifest identity")
        bad("duplicate role",lambda x:x["roles"][1].__setitem__("role","worker"),"duplicate role")
        bad("duplicate logical path",lambda x:x["roles"][1].__setitem__("logical","app/worker.mjs"),"duplicate role")
        bad("traversal source",lambda x:x["roles"][0].__setitem__("source","../outside.mjs"),"noncanonical")
        bad("wrong digest",lambda x:x["roles"][0]["pin"].__setitem__(1,"0"*64),"source digest mismatch")
        bad("wrong stamp",lambda x:x["roles"][0]["stamp"].__setitem__(1,"1"),"source identity")
        bad("missing declared import",lambda x:x["roles"][0].__setitem__("imports",[]),"direct import roster")
        bad("bad logical import",lambda x:x["roles"][0]["imports"][0].__setitem__("target","external"),"logical import target mismatch")
        bad("undeclared target",lambda x:x["roles"][0]["imports"][0].__setitem__("target","missing"),"unknown/duplicate edge")
        bad("wrong literal",lambda x:x["roles"][0].__setitem__("literals",["not present"]),"required literal")
        bad("metadata assertions",lambda x:x["roles"][3].__setitem__("literals",["external"]),"metadata-only")
        bad("conflicting same source",lambda x:x["roles"][2]["pin"].__setitem__(1,"0"*64),"inconsistent source alias")
        raw=enc(m);failed.append(reject("manifest digest",lambda:v.verify(str(root),raw,"0"*64),"manifest digest"))
        dup=raw.replace(b'"activation":false',b'"activation":false,"activation":false',1)
        failed.append(reject("duplicate JSON key",lambda:v.verify(str(root),dup,v.sha(dup)),"duplicate JSON key"))
        # The verifier is deliberately a bounded static line grammar, not a JS parser.
        dyn=mk(root,"derivative/dyn.mjs","const x=import('./helper.mjs');\n","dynamic")
        z=copy.deepcopy(m);z["roles"].append(dyn)
        failed.append(reject("dynamic import",lambda:attempt(root,z),"dynamic import"))
        target=root/"support/helper.mjs";symlink=root/"derivative/link.mjs";symlink.symlink_to(target)
        link=copy.deepcopy(worker);link.update(role="link",source="derivative/link.mjs",logical="app/link.mjs",stamp=v.stamp(symlink.lstat()))
        z=copy.deepcopy(m);z["roles"].append(link);failed.append(reject("symlink leaf",lambda:attempt(root,z),"symlink"))
        symlink_dir=root/"linked";symlink_dir.symlink_to(root/"support",target_is_directory=True)
        link2=copy.deepcopy(helper);link2.update(role="linked",source="linked/helper.mjs",logical="app/linked.mjs")
        z=copy.deepcopy(m);z["roles"].append(link2);failed.append(reject("symlink ancestor",lambda:attempt(root,z),"symlink"))
        p=mk(root,"derivative/physical.mjs","import {helper} from '../support/helper.mjs';\n","physical","app/physical.mjs",imports=[{"specifier":"../support/helper.mjs","target":"helper","resolution":"physical-only"}])
        z=copy.deepcopy(m);z["roles"].append(p);result=attempt(root,z);assert result["relocation_hold_roles"]==["physical"] and result["deployment_ready"] is False
    return failed
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.parse_args()
    negative=tests();assert len(negative)==18
    print(json.dumps({"actual_source_overlay":None,"synthetic_negatives":negative,"synthetic_positives":2,"test_cases":20,"guest":0,"site":0,"network":0},sort_keys=True,separators=(",",":")))
