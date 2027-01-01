
import ast,hashlib,json,stat,time,types
def p(b):return [len(b),hashlib.sha256(b).hexdigest()]
A={};D={};exec(compile(ADAPTER,"absl-adapter","exec"),A);exec(compile(DONOR,"pinned-llvm-parser","exec"),D)
assert p(DONOR.encode())==A["LOCK"]["parserPin"]
modules={x.module for x in ast.walk(ast.parse(ADAPTER)) if isinstance(x,ast.ImportFrom)}
assert modules=={"pathlib"} and not any(isinstance(x,ast.Import) and any(a.name in ("subprocess","socket","urllib.request") for a in x.names) for x in ast.walk(ast.parse(ADAPTER)))
patches={k:v.encode() for k,v in PATCHES.items()};old={k:v.encode() for k,v in RAW.items() if k in A["PATCHED"]}
result,proof=A["patch_bytes"](patches,old,D)
assert len(result)==3 and [x["actualEmptyContextLines"] for x in proof]==[0,4,1] and all(x["actualReverseExact"] for x in proof)
assert sum(map(len,result.values()))==42361
neg=[]
def reject(label,fn):
    try:fn()
    except (A["Hold"],D["Hold"]):neg.append(label)
    else:raise AssertionError(label)
bad=dict(patches);k=A["ORDER"][0];bad[k]=bad[k]+b"\n";reject("wrong-stock-member",lambda:A["patch_bytes"](bad,old,D))
bad=dict(old);k=A["PATCHED"][0];bad[k]=bad[k]+b"\n";reject("wrong-preimage",lambda:A["patch_bytes"](patches,bad,D))
reject("missing-patch",lambda:A["patch_bytes"]({A["ORDER"][0]:patches[A["ORDER"][0]]},old,D))
reject("extra-preimage",lambda:A["patch_bytes"](patches,{**old,"alias":b"x"},D))
# Exact source bytes tested above. Synthetic logical forest uses the real
# source_forest/bound_endpoint with an in-memory filesystem projection only.
def statrow(mode,size=0,ino=1):return [1,ino,mode,1,1000,1000,size,100,100]
def row(k,kind,fp=None,target=None,targetstat=None,ino=1):
    mode={"dir":stat.S_IFDIR|0o500,"file":stat.S_IFREG|0o400,"sym":stat.S_IFLNK|0o777}[kind]
    s=statrow(mode,fp[0] if fp else (len(target) if target else 0),ino)
    return {"path":k,"kind":kind,"explicit":True,"pin":fp,"rawLink":target,"relativeTarget":target,
            "physicalIdentity":{"stat9":s,"actualResolvedRelative":target,"actualResolvedStat9":targetstat}}
class FakePath:
    def __init__(self,reader,path=""):self.reader=reader;self.path=path
    def joinpath(self,*x):return FakePath(self.reader,"/".join(v for v in (self.path,*x) if v))
    def resolve(self,strict=True):return self
    def lstat(self):
        t=self.reader.rows[self.path]["physicalIdentity"]["stat9"]
        return types.SimpleNamespace(**dict(zip(("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns"),t)))
    def __eq__(self,x):return isinstance(x,FakePath) and self.reader is x.reader and self.path==x.path
    def __str__(self):return "/synthetic/"+self.reader.role+("/"+self.path if self.path else "")
class Reader:
    def __init__(self,role,rows):self.role=role;self.rows=rows;self.root=FakePath(self)
    def entry(self,p):return self.rows.get(p)
    def children(self,p):
        return sorted(k.rpartition("/")[2] for k in self.rows if k and k.rpartition("/")[0]==p)
    def symlinks(self):return sorted(k for k,v in self.rows.items() if v["kind"]=="sym")
    def endpoint(self,p):
        q=self.rows[p];z=q["physicalIdentity"];t=z["actualResolvedRelative"] if q["kind"]=="sym" else p;v=self.rows[t]
        return {"physicalRole":self.role,"physicalRelative":t,"physicalKind":v["kind"],"actualResolvedStat9":v["physicalIdentity"]["stat9"]}
    def endpoint_rejoin(self,e):return e==self.endpoint(e["physicalRelative"])
r={k:row(k,"dir",ino=10+i) for i,k in enumerate((*A["DIRS"],"absl/status"))}
r.update({k:row(k,"file",v,ino=50+i) for i,(k,v) in enumerate(A["LOCK"]["rawFiles"].items())})
r["README.md"]=row("README.md","file",p(b"x"),ino=60)
r["alias"]=row("alias","sym",target="absl/status",targetstat=r["absl/status"]["physicalIdentity"]["stat9"],ino=61)
x={k:row(k,"file",v,ino=70+i) for i,(k,v) in enumerate(A["LOCK"]["xlaMembers"].items())}
ra={k:r[k] for k in A["LOCK"]["rawFiles"]};xa=dict(x)
rr=Reader(A["RAW"],r);xr=Reader(A["XLA"],x);d=time.monotonic_ns()+5_000_000_000;guard=lambda:None
def forest():return A["source_forest"](rr,xr,ra,xa,result,d,guard)
rows=forest();its={v["path"]:v for v in rows}
assert {k for k,v in its.items() if v["kind"]=="file"}==set(A["PATCHED"])
assert its["BUILD.bazel"]["kind"]=="sym" and its["BUILD.bazel"]["endpoint"]["physicalRole"]==A["XLA"] and its["BUILD.bazel"]["endpoint"]["physicalRelative"]==A["WRAPPER"]
assert its["absl/status"]["endpoint"]["physicalRole"]==A["RAW"] and its["alias"]["endpoint"]["physicalRelative"]=="absl/status"
assert its["README.md"]["endpoint"]["physicalRole"]==A["RAW"]
r["alias"]=row("alias","sym",target="absl/base",targetstat=r["absl/base"]["physicalIdentity"]["stat9"],ino=61)
reject("directory-alias-crosses-patch",forest)
r["alias"]=row("alias","sym",target="absl/base/config.h",targetstat=r["absl/base/config.h"]["physicalIdentity"]["stat9"],ino=61)
reject("leaf-alias-crosses-patch",forest)
r["alias"]=row("alias","sym",target="absl/status",targetstat=r["absl/status"]["physicalIdentity"]["stat9"],ino=61)
saved=x[A["WRAPPER"]];x[A["WRAPPER"]]={**saved,"pin":p(b"wrong")}
reject("wrong-wrapper",forest);x[A["WRAPPER"]]=saved
saved=r[A["ROOT_BUILD"]];r.pop(A["ROOT_BUILD"])
reject("missing-raw-root-build",forest);r[A["ROOT_BUILD"]]=saved
rr.children=lambda _:["absl","BUILD.bazel","absl"]
reject("duplicate-child",forest)
print(json.dumps({"actualRealSourcePatchReplays":len(proof),"physicalExecution":False,"actualRawBodies":sum(map(len,old.values())),"actualFinalBytes":sum(map(len,result.values())),"actualExactForwardReverse":[[x["path"],x["actualLine"],x["declaredOldLine"],x["actualEmptyContextLines"],x["newPin"]] for x in proof],"syntheticForestRows":len(rows),"syntheticXlaAliasRows":sum(v.get("endpoint",{}).get("physicalRole")==A["XLA"] for v in rows),"negatives":neg,"actualWrites":False},sort_keys=True))
