"""Strict offline verification for bounded, independently receipted native stages."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

MIB=1<<20
MAX_OBJECT=8*MIB
MAX_STAGE=32*MIB
MAGIC=b"\0asm\1\0\0\0"
SDK_ARCHIVE="b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4"
MANIFEST="183a663f8f80237b516d764b07df8c4b3a13c2f524b86bb32b358271ed2c63ce"
PATCHED={
    "include/xgboost/span.h":"9f91cdcac99400ada71d28bef4fbaf2915d96ba5d4ba5d4386629344a98f2cdc",
    "src/collective/comm_group.cc":"88df4fdae03b69a6bfcca85b545887ee0eadc5f1739f5400e3e384b31d13ead8",
    "src/collective/comm.h":"2459942042d0d4a21bd341be8b21ef1bf794ed21989b906e2b6fd791c27c7b7e",
    "src/common/io.cc":"0affc848e1305850fe6dd4215b562bbe6575580eb18bd66778168e8e02239cc2",
    "src/common/threadpool.h":"b98545a6ae5a14baea88f569f3d634dd043f01f6eba37f642a9c98b5dfd1a0bc",
    "dmlc-core/include/dmlc/filesystem.h":"01b1cbf5e6b4cf08af5b5c49051de41e1c4a3298665c87960a709931f2eeefad",
    "dmlc-core/src/data/text_parser.h":"fd2329cf71f97e5a71a6ecc6d155e71fdb4524b2ebc024249660e9d7132e7d59",
}
# Pins cover SDK and include tree, not merely each directly compiled TU.
FLAGS=["--target=wasm32-wasip1","--sysroot=<SDK>/share/wasi-sysroot","-std=c++17","-O1","-g0",
       "-DNDEBUG","-ffp-contract=off","-fno-fast-math","-ffile-prefix-map=<SRC>=/src/xgboost",
       "-fwasm-exceptions","-mllvm","-wasm-use-legacy-eh=false","-DDMLC_CMAKE_LITTLE_ENDIAN=1",
       "-DDMLC_ENABLE_STD_THREAD=0","-DDMLC_LOG_STACK_TRACE=0","-DDMLC_USE_FOPEN64=0",
       "-DDMLC_USE_HDFS=0","-DDMLC_USE_S3=0","-DDMLC_USE_AZURE=0","-I<SRC>/include",
       "-I<SRC>/dmlc-core/include"]
DMLC_IO=["line_split","recordio_split","indexed_recordio_split","input_split_base","filesys","local_filesys"]

def require(ok, why):
    if not ok: raise ValueError(why)

def sha(b): return hashlib.sha256(b).hexdigest()

def filehash(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def wire(o): return (json.dumps(o, sort_keys=True, separators=(",",":"))+"\n").encode()

def read_document(path, expected):
    data=path.read_bytes()
    require(len(data)<=MAX_STAGE and sha(data)==expected,"unexpected document digest")
    value=json.loads(data)
    require(wire(value)==data,"document is not canonical")
    return value

def within(root, rel):
    p=root/rel
    require(not Path(rel).is_absolute() and ".." not in Path(rel).parts
            and p.resolve().is_relative_to(root.resolve()) and not p.is_symlink(),"unsafe source path")
    return p

def make_plan(src, manifest, probe, tus):
    raw=manifest.read_bytes()
    require(sha(raw)==MANIFEST,"source manifest mismatch")
    entries=json.loads(raw)
    tree={}
    for repo,_,path,mode,blob,size in entries:
        rel=path if repo=="xgboost" else "dmlc-core/"+path
        p=within(src,rel); data=p.read_bytes()
        expected=PATCHED.get(rel)
        if expected:
            require(sha(data)==expected,"adapted source digest differs: "+rel)
        else:
            require(len(data)==size and hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==blob,
                    "original source differs: "+rel)
        require(p.stat().st_mode & 0o777==int(mode[-3:],8),"source mode mismatch: "+rel)
        tree[rel]=sha(data)
    require(len(tree)==425 and set(tree)=={p.relative_to(src).as_posix() for p in src.rglob("*") if p.is_file()},
            "incomplete or extra tree")
    require(filehash(probe)=="2c50f9a108150604d8daa1bd599eb81da72346487a7ceff5e8fb4dd5fa3b63a1","bad probe")
    require(filehash(tus)=="5116e5fd6b123eb5f4133d6052e6e59ea30c7cae51ee81c1fd332e4dda8e033d","changed TU order")
    order=sorted(p for p in tree if re.fullmatch(r"dmlc-core/src/[^/]+\.cc",p))
    order += [f"dmlc-core/src/io/{name}.cc" for name in DMLC_IO]+tus.read_text().splitlines()+["legacy_probe.cc"]
    require(len(order)==103 and len(set(order))==103,"unexpected unit inventory")
    return {"format":"lx-xgb-native-plan-1","source_manifest":MANIFEST,
            "adapted_tree":sha(wire(tree)),"sdk_archive":SDK_ARCHIVE,"flags":FLAGS,
            "stages":[[{"id": f"{i:03}.o","source":name,
                         "source_sha256":tree.get(name, filehash(probe))}
                        for i,name in enumerate(order) if group<=i<group+8]
                      for group in range(0,len(order),8)]}

def object_format(data):
    def uleb(pos, end):
        val=0
        for shift in range(0,35,7):
            if pos>=end: raise ValueError("truncated WASM integer")
            x=data[pos]; pos+=1
            val |= (x&127)<<shift
            if not x&128:
                require(val < 1<<32,"oversized WASM integer")
                return val,pos
        raise ValueError("invalid WASM integer")
    require(data.startswith(MAGIC),"bad WASM magic")
    pos=len(MAGIC); links=0
    while pos<len(data):
        section=data[pos]; size,pos=uleb(pos+1,len(data)); end=pos+size
        require(end<=len(data) and section!=8,"invalid WASM section or implicit start")
        if section==0:
            n,q=uleb(pos,end)
            require(q+n<=end,"malformed WASM custom section")
            if data[q:q+n]==b"linking":
                version,_=uleb(q+n,end)
                require(version==2,"unexpected object linking metadata version")
                links+=1
        pos=end
    require(links==1,"not an LLVM WASM relocatable object")

def read_objects(objroot, expected):
    data={}
    for row in expected:
        name=row["id"]; p=within(objroot,name)
        require(p.is_file() and 8<=p.stat().st_size<=MAX_OBJECT,"missing or oversized object: "+name)
        b=p.read_bytes()
        object_format(b)
        data[name]=b
    require(sum(map(len,data.values()))<=MAX_STAGE,"stage too large")
    return data

def snapshot(plan, plan_sha, stage, objroot, start, terminal, archive):
    require(re.fullmatch(r"[0-9a-f]{40}",start) is not None,"expected immutable GitHub start commit")
    require(0<=stage<len(plan["stages"]),"invalid stage")
    evidence=terminal.read_bytes()
    require(evidence==wire({"exit":0,"plan":plan_sha,"stage":stage,"start":start,
                           "state":"success","units":[x["id"] for x in plan["stages"][stage]]}),
            "stage terminal is unresolved, failed, mismatched, or not canonical")
    objects=read_objects(objroot,plan["stages"][stage])
    # ZIP stored entries keep verification bounded; no extraction of untrusted filenames.
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_STORED) as z:
        for name,b in objects.items():
            z.writestr(zipfile.ZipInfo(name), b)
    packet=buf.getvalue()
    with archive.open("xb") as f: f.write(packet)
    return {"format":"lx-xgb-native-checkpoint-1","plan":plan_sha,"stage":stage,
            "start":start,"terminal_sha256":sha(evidence),"bundle_bytes":len(packet),
            "bundle_sha256":sha(packet),
            "objects":[{"id":name,"bytes":len(b),"sha256":sha(b)} for name,b in objects.items()]}

def recover(plan, plan_sha, expected_stage, start, terminal_sha, receipt, archive, out):
    require(0<=expected_stage<len(plan["stages"]),"invalid target stage")
    require(receipt["format"]=="lx-xgb-native-checkpoint-1" and receipt["plan"]==plan_sha
            and receipt["stage"]==expected_stage and receipt["start"]==start
            and receipt["terminal_sha256"]==terminal_sha,"mismatched checkpoint identity")
    require(0<receipt["bundle_bytes"]<=MAX_STAGE+65536
            and archive.stat().st_size==receipt["bundle_bytes"],"bundle size mismatch")
    blob=archive.read_bytes()
    require(sha(blob)==receipt["bundle_sha256"],"bundle digest mismatch")
    expected=[row["id"] for row in plan["stages"][expected_stage]]
    require([row["id"] for row in receipt["objects"]]==expected,"checkpoint units differ")
    recovered=[]
    with zipfile.ZipFile(io.BytesIO(blob),"r") as z:
        require(z.namelist()==expected,"unexpected archive contents or order")
        for item, row in zip(z.infolist(),receipt["objects"],strict=True):
            require(item.compress_type==zipfile.ZIP_STORED
                    and 8<=row["bytes"]<=MAX_OBJECT and item.file_size==item.compress_size==row["bytes"],
                    "unexpected archive member format")
            b=z.read(item)
            require(sha(b)==row["sha256"],"object digest mismatch")
            object_format(b)
            recovered.append((row["id"],b))
    require(sum(len(b) for _,b in recovered)<=MAX_STAGE,"checkpoint budget exceeded")
    if out is not None:
        out.mkdir()
        for name,b in recovered:
            with (out/name).open("xb") as f: f.write(b)
    return {"objects":len(recovered),"stage":expected_stage,"bundle_sha256":sha(blob)}

def main():
    ap=argparse.ArgumentParser()
    sub=ap.add_subparsers(dest="mode",required=True)
    p=sub.add_parser("plan")
    for n in ("source","manifest","probe","tus"): p.add_argument(n,type=Path)
    for mode in ("seal","restore"):
        p=sub.add_parser(mode)
        p.add_argument("plan",type=Path)
        p.add_argument("plan_sha")
        p.add_argument("stage",type=int)
        if mode=="seal":
            p.add_argument("objects",type=Path)
            p.add_argument("start")
            p.add_argument("terminal",type=Path)
        else:
            p.add_argument("receipt",type=Path)
            p.add_argument("receipt_sha")
            p.add_argument("start")
            p.add_argument("terminal_sha")
        p.add_argument("archive",type=Path)
        if mode=="restore": p.add_argument("out",type=Path)
    a=ap.parse_args()
    if a.mode=="plan":
        print(wire(make_plan(a.source,a.manifest,a.probe,a.tus)).decode(),end="")
    else:
        plan=read_document(a.plan,a.plan_sha)
        if a.mode=="seal":
            v=snapshot(plan,a.plan_sha,a.stage,a.objects,a.start,a.terminal,a.archive)
        else:
            receipt=read_document(a.receipt,a.receipt_sha)
            v=recover(plan,a.plan_sha,a.stage,a.start,a.terminal_sha,receipt,a.archive,a.out)
        print(wire(v).decode(),end="")

if __name__=="__main__": main()
