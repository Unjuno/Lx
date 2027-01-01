#!/usr/bin/env python3
"""Post-release exact graph leaf projection against prior owned material index.

No graph path is used as a filesystem path or fetched. The exact complete
same-run target material adapter must already have pinned a canonical sorted
index of authorized artifact-relative source/generated file pins. Missing
leaves H in subsequent graph inspector; no action-key or plan admission.
"""
import hashlib,json,os,stat,time
from pathlib import Path
import aquery_inspector as A
CAP=128*1024*1024
ROW_CAP=8192
INDEX_ROWS=500000
def need(c,code):A.need(c,code)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def tick(d):need(type(d) is int and time.monotonic_ns()<=d,"input-projection-deadline")
def ident(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def leaves(g,d):
    """Exact structural first projection only; full inspect validates again."""
    tick(d);g=A.obj(g,"artifacts actions targets depSetOfFiles configuration aspectDescriptors ruleClasses pathFragments")
    budget=A.Budget()
    fragments=A.table(g.get("pathFragments",[]),"id label parentId");paths=A.expand_paths(fragments,budget)
    artifacts=A.table(g.get("artifacts",[]),"id pathFragmentId isTreeArtifact")
    ap={}
    for k,r in artifacts.items():
        tick(d);f=A.uint(r.get("pathFragmentId"));need(f in paths,"artifact-path");ap[k]=paths[f]
    need(len(set(ap.values()))==len(ap),"ambiguous-artifact-path")
    ds=A.table(g.get("depSetOfFiles",[]),"id transitiveDepSetIds directArtifactIds")
    deps={}
    for k,r in ds.items():
        tick(d);direct=A.ids(r.get("directArtifactIds",[]));trans=A.ids(r.get("transitiveDepSetIds",[]))
        A.refs(direct,artifacts);A.refs(trans,ds);deps[k]=(direct,trans);budget.tick(len(direct)+len(trans))
    A.acyclic({k:v[1] for k,v in deps.items()},budget)
    output=set();inputsets=set()
    for row in A.ls(g.get("actions",[]),A.MAX_ACTIONS):
        tick(d);need(type(row) is dict,"schema-fields")
        v=A.ids(row.get("outputIds",[]));t=A.ids(row.get("inputDepSetIds",[]))
        A.refs(v,artifacts);A.refs(t,deps);need(v and not output.intersection(v),"duplicate-producer")
        output.update(v);inputsets.update(t)
    used=A.dep_members(inputsets,deps,budget);v={ap[k] for k in used if k not in output}
    need(len(v)<=A.MAX_ROWS,"inventory-shape");tick(d)
    return v
def project_index(index,expected,wanted,d,post_guard):
    need(index.is_absolute() and index.resolve(strict=True)==index,"input-index-path")
    expected=A.pin(expected);s=index.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size==expected[0] and 0<s.st_size<=CAP,
         "input-index-size")
    fd=os.open(index,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    found={};gen={};tools=[];h=hashlib.sha256();count=n=0;prev=None
    with os.fdopen(fd,"rb") as f:
        need(ident(s)==ident(os.fstat(f.fileno())),"input-index-rejoin")
        while True:
            tick(d);raw=f.readline(ROW_CAP+1)
            if not raw:break
            count+=1;n+=len(raw);need(count<=INDEX_ROWS and n<=CAP and len(raw)<=ROW_CAP and raw.endswith(b"\n"),
                 "input-index-cap")
            row=json.loads(raw[:-1].decode("ascii"),object_pairs_hook=A.unique_obj)
            need(canonical(row)+b"\n"==raw and type(row) is dict and set(row)=={"artifact","kind","pin","role"},
                 "input-index-schema")
            p=A.path(row["artifact"]);v=A.pin(row["pin"])
            need((prev is None or p>prev) and row["kind"] in ("source","generated") and
                 row["role"] in ("ordinary","stock-sdk-toolchain") and
                 (row["kind"]=="generated")==p.startswith("bazel-out/") and
                 (row["role"]!="stock-sdk-toolchain" or row["kind"]=="source"),
                 "input-index-schema")
            prev=p;h.update(raw)
            if p in wanted:
                if row["kind"]=="generated":gen[p]=v
                else:found[p]=v
                if row["role"]=="stock-sdk-toolchain":tools.append(p)
            if count%1024==0:
                q=post_guard();need(type(q) is dict and q.get("actualGuardGO") is True,"input-projection-resource")
        need([n,h.hexdigest()]==expected and ident(s)==ident(os.fstat(f.fileno()))==ident(index.lstat()),
             "input-index-rejoin")
    tick(d)
    return {"actualPreownedSourcePins":found,"actualPreownedGeneratedPins":gen,"actualToolchainInputArtifacts":tools},count
def inspect_with_preowned_index(graph,graphpin,index,indexpin,actual_target_policy,d,post_guard):
    # actual_target_policy supplied only by the exact reviewed same-run
    # target material/LLVM configure adapter, not invented from graph fields.
    before=post_guard();need(type(before) is dict and before.get("actualGuardGO") is True,"input-projection-resource")
    wanted=leaves(graph,d);inventory,count=project_index(index,indexpin,wanted,d,post_guard)
    raw=canonical(inventory);need(len(raw)<=A.MAX_POLICY,"input-inventory-cap")
    ip=[len(raw),hashlib.sha256(raw).hexdigest()]
    need(type(actual_target_policy) is dict and set(actual_target_policy)=={
         "actualTargetSdkRoot","actualTargetSysroot","actualTargetCompilerPaths","actualHostCompilerPaths",
         "actualHostExecutionPlatforms","actualAllowedHostGeneratorMnemonics"},"input-target-policy")
    policy={**actual_target_policy,**inventory,"actualInputInventoryPin":ip}
    result=A.inspect(graph,policy)
    after=post_guard();need(type(after) is dict and after.get("actualGuardGO") is True,"input-projection-resource");tick(d)
    result["graphPin"]=A.pin(graphpin);result["inputInventoryPin"]=ip
    result["actualPriorMaterialIndexPin"]=indexpin;result["actualPriorMaterialIndexRows"]=count
    result["actualProjectedLeafCount"]=len(wanted);result["actualMissingPriorLeaves"]=len(wanted-set(inventory["actualPreownedSourcePins"])-set(inventory["actualPreownedGeneratedPins"]))
    result["status"]="H" if result["futureCompileHoldCounts"] else "GO-graph-only"
    need(result["futureCompileAdmission"] is False,"input-projection-no-build")
    return result,inventory,policy
