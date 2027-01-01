#!/usr/bin/env python3
"""Graph logical-key lookup in existing sealed material ledgers, no FS path use.

The actual target material adapter must create the complete authenticated raw
and derived ledgers, exact authorized sparse-link map, and immutable receipt
before actor start. This reader cannot create a provider or infer an alias.
No graph-derived open, fetch, compiler, generated content or pin creation.
"""
import hashlib,json,os,re,sqlite3,stat,time,urllib.parse
from pathlib import Path
import aquery_inspector as A
from aquery_input_projector import leaves,canonical,tick,need,ident
from target_raw_material_ledger import path_pin,DB_CAP,A as ACQUISITION
M=1024*1024
MAX_ROLES=64;MAX_ALIAS_STEPS=16;MAX_COMPONENTS=64;MAX_USED=100000;MAX_USED_BYTES=min(128*M,A.MAX_POLICY)
SOURCE_SQL="SELECT path,kind,explicit,sz,sha,raw,target,st FROM entries WHERE path=?"
ALIAS_SQL="SELECT target_role,target_path,raw,relative_target,source_stat,target_stat,target_kind,explicit FROM aliases WHERE source_role=? AND path=?"
SYMS_SQL="SELECT path,kind,explicit,sz,sha,raw,target,st FROM entries WHERE path>? AND kind='sym' ORDER BY path LIMIT 1"
PLAN_EXPECTED={
    SOURCE_SQL:"SEARCH entries USING PRIMARY KEY (path=?)",
    ALIAS_SQL:"SEARCH aliases USING PRIMARY KEY (source_role=? AND path=?)",
    SYMS_SQL:"SEARCH entries USING PRIMARY KEY (path>?)",
}
def indexed_plan(c,sql,args):
    need(sql in PLAN_EXPECTED,"logical-material-db-index")
    cur=c.execute("EXPLAIN QUERY PLAN "+sql,args)
    try:
        q=cur.fetchmany(2)
        need(len(q)==1 and len(q[0])==4 and q[0][3]==PLAN_EXPECTED[sql],"logical-material-db-index")
    finally:cur.close()
def rel(s,allow_root=False):
    if allow_root and s=="":return s
    A.path(s);need(s.isascii() and len(s.split("/"))<=MAX_COMPONENTS and
                   all(0<len(p)<=255 and ":" not in p and all(32<=ord(c)<=126 for c in p) for p in s.split("/")),
                   "logical-material-path")
    return s
def role_name(s):
    need(type(s) is str and re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",s),"logical-material-role");return s
def stat9(v):
    need(type(v) is list and len(v)==9 and all(type(x) is int for x in v),"logical-material-stat");return v
def role_policies(rows):
    # This policy belongs to the complete current pre-actor role receipt.
    # A materialized CMake header used as a source input is classified as
    # source here, distinct from an as-yet unproduced graph output.
    need(type(rows) is dict and 1<=len(rows)<=MAX_ROLES,"logical-material-role")
    locks=[x for x in ACQUISITION.LOCKS if x["role"]=="sdk34"]
    need(len(locks)==1 and type(locks[0]["exact"]) is int,"logical-material-role")
    exact_sdk=A.pin([locks[0]["exact"],locks[0]["sha"]])
    out={}
    for role,r in rows.items():
        role_name(role)
        need(type(r) is dict and r.get("actualCompleteCurrentRoleVerified") is True,"logical-material-authority")
        k=r.get("actualArtifactLeafKind");sdk=r.get("actualStockSdkProvider");ar=r.get("actualAllowedAliasEndpointRoles")
        need(k in ("source","generated") and type(sdk) is bool and sdk==(role=="sdk34") and
             type(ar) is list and 1<=len(ar)<=MAX_ROLES and all(type(x) is str and x in rows for x in ar) and
             ar==sorted(set(ar)) and role in ar,"logical-material-role")
        if sdk:
            need(k=="source" and r.get("actualRoleLedgerKind")=="raw" and
                 r.get("actualSameRunOfficialArchivePin")==exact_sdk and ar==[role],"logical-material-role")
        if k=="generated":
            need(not sdk and ar==[role],"logical-material-role")
        out[role]={"kind":k,"stockSdkProvider":sdk,"aliasEndpointRoles":ar}
    for role,r in out.items():
        need(all(out[x]["kind"]==r["kind"] for x in r["aliasEndpointRoles"]),"logical-material-role")
    return out
def role_policy_pin(policy):
    raw=canonical(policy);need(0<len(raw)<=M,"logical-material-role")
    return [len(raw),hashlib.sha256(raw).hexdigest()]
def alias_endpoint(policy,source,target):
    need(source in policy and target in policy and target in policy[source]["aliasEndpointRoles"] and
         policy[source]["kind"]==policy[target]["kind"] and
         (policy[source]["kind"]!="generated" or source==target),"logical-material-role")
def repository_role_map(mappings,repos,policy):
    need(type(mappings) is dict and type(repos) is dict and
         set(mappings)-{"__generated__"}==set(repos)|{"__main__","bazel_tools","rules_java_builtin"} and
         "__main__" in mappings,"logical-material-role")
    for rk,m in mappings.items():
        role_name(rk)
        need(type(m) is dict and set(m)=={"role","prefix","kind","toolchain"} and m["role"] in policy and
             m["kind"]==policy[m["role"]]["kind"] and type(m["toolchain"]) is bool and
             ((rk=="__generated__")== (m["kind"]=="generated")) and
             m["toolchain"]==(rk=="lx_wasi_sdk34"),"logical-material-role")
        rel(m["prefix"],True);r=policy[m["role"]]
        if m["toolchain"]:
            need(m["kind"]=="source" and "sdk34" in r["aliasEndpointRoles"],"logical-material-role")
        else:
            need(not r["stockSdkProvider"],"logical-material-role")
    return mappings
def check_material_role_policy(material):
    policy=role_policies(material["actualSealedRoleLedgers"])
    need(material.get("actualBoundAliasRolePolicyPin")==role_policy_pin(policy),"logical-material-authority")
    repository_role_map(material["actualArtifactRepositoryRoleMap"],material["actualSelectedRepositoryRootRows"],policy)
    return policy
def physical_classification(policy,mapping,rr):
    need(rr in policy and mapping["role"] in policy and
         policy[rr]["kind"]==mapping["kind"]==policy[mapping["role"]]["kind"],"logical-material-role")
    if mapping["kind"]=="generated":need(rr==mapping["role"],"logical-material-role")
    # The logical SDK repository may contain genuine wrapper/config source
    # files as well as links into the exact official SDK. Only the latter
    # physical provider earns the stock-SDK artifact tag.
    sdk=policy[rr]["stockSdkProvider"]
    need(not sdk or mapping["toolchain"] is True,"logical-material-role")
    return mapping["kind"],sdk

class SealedDB:
    def __init__(self,row,d,guard,role_db):
        self.path=Path(row["actualLedgerPath"]);self.pin=A.pin(row["actualLedgerPin"]);self.sig=stat9(row["actualLedgerStat9"]);self.c=None
        need(self.path.is_absolute() and self.path.resolve(strict=True)==self.path and 0<self.pin[0]<=DB_CAP and self.pin[0]==self.sig[6] and
             stat.S_ISREG(self.sig[2]) and self.sig[3]==1 and not self.sig[2]&0o222 and
             all(not os.path.lexists(Path(str(self.path)+s)) for s in ("-journal","-wal","-shm")),"logical-material-db")
        p,st=path_pin(self.path,DB_CAP,d,guard);need(p==self.pin and st==self.sig,"logical-material-db-rejoin")
        uri="file:"+urllib.parse.quote(str(self.path),safe="/")+"?mode=ro&immutable=1"
        try:
            self.c=sqlite3.connect(uri,uri=True,timeout=0.0,isolation_level=None)
            self.c.execute("PRAGMA query_only=ON");self.c.execute("PRAGMA trusted_schema=OFF")
            self.c.execute("PRAGMA mmap_size=0");self.c.execute("PRAGMA cache_size=-512")
            need(self.c.execute("PRAGMA query_only").fetchone()==(1,),"logical-material-db")
            indexed_plan(self.c,SOURCE_SQL if role_db else ALIAS_SQL,("",) if role_db else ("",""))
            self.check(d)
        except BaseException:self.close();raise
    def check(self,d):
        tick(d);need(self.path.resolve(strict=True)==self.path and list(ident(self.path.lstat()))==self.sig and
                     all(not os.path.lexists(Path(str(self.path)+s)) for s in ("-journal","-wal","-shm")),"logical-material-db-rejoin")
    def close(self):
        if self.c is not None:self.c.close();self.c=None

def decode_row(row,p):
    if row is None:return None
    q,kind,explicit,sz,sha,raw,target,identity=row
    need(q==p and kind in ("dir","file","hard","sym") and explicit in (0,1) and isinstance(identity,str) and len(identity)<=8192,"logical-material-row")
    z=json.loads(identity,object_pairs_hook=A.unique_obj)
    need(type(z) is dict and set(z)=={"stat9","actualResolvedRelative","actualResolvedStat9"} and canonical(z).decode("ascii")==identity,
         "logical-material-row")
    stat9(z["stat9"])
    if kind in ("file","hard"):
        pin=A.pin([sz,sha]);need(stat.S_ISREG(z["stat9"][2]) and z["stat9"][6]==pin[0],"logical-material-row")
    else:
        need(sz is None and sha is None,"logical-material-row");pin=None
    if kind=="sym":need(explicit==1 and stat.S_ISLNK(z["stat9"][2]) and type(raw) is str and 0<len(raw)<=4096 and
                        type(target) is str and z["actualResolvedRelative"] is not None and z["actualResolvedStat9"] is not None,
                        "logical-material-alias")
    else:
        need(z["actualResolvedRelative"] is None and z["actualResolvedStat9"] is None,"logical-material-row")
        if kind=="dir":need(stat.S_ISDIR(z["stat9"][2]),"logical-material-row")
    return {"path":q,"kind":kind,"explicit":explicit,"pin":pin,"raw":raw,"target":target,"physical":z}

def resolve_key(role,p,lookup,alias,policy,d):
    seen=set();suffix=[]
    for step in range(MAX_ALIAS_STEPS+1):
        tick(d);role=role_name(role);p=rel(p);need((role,p) not in seen,"logical-material-cycle");seen.add((role,p))
        row=lookup(role,p);tail=[]
        if row is not None and row["kind"] in ("file","hard"):return role,p,row["pin"],row["physical"]["stat9"]
        if row is None:
            parts=p.split("/")
            for n in range(len(parts)-1,0,-1):
                q="/".join(parts[:n]);v=lookup(role,q);tick(d)
                if v is not None:
                    if v["kind"]=="sym":row=v;tail=parts[n:]
                    break
        need(row is not None and row["kind"]=="sym" and row["explicit"]==1,"logical-material-missing")
        need(step<MAX_ALIAS_STEPS,"logical-material-alias-depth")
        v=alias(role,row["path"])
        need(type(v) is tuple and len(v)==8,"logical-material-alias")
        tr,tp,raw,source_relative_target,srcstat,dststat,kind,explicit=v
        tr=role_name(tr);alias_endpoint(policy,role,tr);tp=rel(tp,True);ss=json.loads(srcstat,object_pairs_hook=A.unique_obj);ds=json.loads(dststat,object_pairs_hook=A.unique_obj)
        need(canonical(ss).decode("ascii")==srcstat and canonical(ds).decode("ascii")==dststat and
             stat9(ss)==row["physical"]["stat9"] and stat9(ds)==row["physical"]["actualResolvedStat9"] and
             tp==row["physical"]["actualResolvedRelative"] and raw==row["raw"] and source_relative_target==row["target"] and explicit==1 and
             kind in ("dir","file","hard"),"logical-material-alias")
        target=lookup(tr,tp)
        need(target is not None and target["kind"]==kind and target["physical"]["stat9"]==ds and
             (not tail or kind=="dir"),"logical-material-alias")
        need(not tail or len(tail)+len(tp.split("/"))<=MAX_COMPONENTS,"logical-material-path")
        p="/".join(([tp] if tp else [])+tail);role=tr
        if not p:raise A.Hold("logical-material-directory-leaf")
    raise A.Hold("logical-material-alias-depth")

def project_used(graph,graphpin,material,policy,d,post_guard):
    need(material.get("actualCompleteSameRunSealedRoleLedgersVerified") is True and
         material.get("actualCompleteAuthorizedSparseAliasMapVerified") is True,"logical-material-authority")
    rows=material["actualSealedRoleLedgers"];roles=material["actualArtifactRepositoryRoleMap"]
    role_policy=check_material_role_policy(material)
    owned=Path(material["actualOwnedTargetLedgerRoot"]);need(owned.is_absolute() and owned.resolve(strict=True)==owned and owned.is_dir(),"logical-material-authority")
    need(type(rows) is dict and 1<=len(rows)<=MAX_ROLES and type(roles) is dict and
         set(roles)<=set(["__main__","__generated__"]+[k for k in roles if re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",k)]) and
         "__main__" in roles and all(role_name(k) and type(v) is dict and v["actualCompleteCurrentRoleVerified"] is True for k,v in rows.items()),
         "logical-material-authority")
    def guard():
        z=post_guard();need(type(z) is dict and z.get("actualGuardGO") is True,"logical-material-resource")
    db={};aliases=None;out={};gen={};tools=[];size=0
    try:
        for name,r in sorted(rows.items()):
            q=Path(r["actualLedgerPath"]);need(q.is_relative_to(owned) and q!=owned,"logical-material-authority");db[name]=SealedDB(r,d,guard,True)
        ar=material["actualAuthorizedSparseAliasLedger"];q=Path(ar["actualLedgerPath"])
        need(q.is_relative_to(owned) and q!=owned,"logical-material-authority");aliases=SealedDB(ar,d,guard,False)
        def lookup(role,p):
            need(role in db,"logical-material-role");tick(d)
            row=db[role].c.execute(SOURCE_SQL,(p,)).fetchone()
            return decode_row(row,p)
        def alias(role,p):
            tick(d);return aliases.c.execute(ALIAS_SQL,(role,p)).fetchone()
        wanted=leaves(graph,d);need(len(wanted)<=MAX_USED,"logical-material-cap")
        for i,artifact in enumerate(sorted(wanted)):
            p=rel(artifact);parts=p.split("/")
            if parts[0]=="external":
                need(len(parts)>=3 and parts[1] in roles,"logical-material-role");rk=parts[1];p="/".join(parts[2:])
            elif parts[0]=="bazel-out":
                need("__generated__" in roles,"logical-material-missing");rk="__generated__"
            else:rk="__main__"
            mapping=roles[rk];prefix=rel(mapping["prefix"],True)
            rr,q,pin,st=resolve_key(mapping["role"],"/".join(([prefix] if prefix else [])+[p]),lookup,alias,role_policy,d)
            kind,sdk=physical_classification(role_policy,mapping,rr)
            target=gen if kind=="generated" else out
            need(artifact not in target,"logical-material-collision");target[artifact]=pin
            if sdk:tools.append(artifact)
            size+=len(canonical({"artifact":artifact,"kind":kind,"pin":pin,"role":"stock-sdk-toolchain" if sdk else "ordinary"}))+1
            need(size<=MAX_USED_BYTES,"logical-material-cap")
            if i%1024==0:guard()
        for q in db.values():q.check(d)
        aliases.check(d);guard()
    finally:
        if aliases is not None:aliases.close()
        for q in db.values():q.close()
    inv={"actualPreownedSourcePins":out,"actualPreownedGeneratedPins":gen,"actualToolchainInputArtifacts":tools}
    raw=canonical(inv);need(len(raw)<=A.MAX_POLICY,"input-inventory-cap");ip=[len(raw),hashlib.sha256(raw).hexdigest()]
    pol={**policy,**inv,"actualInputInventoryPin":ip};result=A.inspect(graph,pol)
    result.update({"graphPin":A.pin(graphpin),"inputInventoryPin":ip,"actualProjectedLeafCount":len(out)+len(gen),
                   "actualNoGraphPathFilesystemOperand":True,"actualCompletePriorLogicalIndexExpanded":False,
                   "status":"H" if result["futureCompileHoldCounts"] else "GO-graph-only"})
    need(result["futureCompileAdmission"] is False,"input-projection-no-build");tick(d);guard()
    return result,inv,pol
