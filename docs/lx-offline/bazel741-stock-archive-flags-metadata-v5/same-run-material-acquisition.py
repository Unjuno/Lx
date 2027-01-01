#!/usr/bin/env python3
"""Selected public source archives, exact existing project lock, one run only.

No actual source is downloaded until a separately authorized controller invokes
this code. Downloads precede network close, all paths remain in one owned
runner material root. No cache/upload/source sharing. Authenticated raw source
extraction is not a claim of selected material/LLVM config or compile closure.
"""
import gzip,hashlib,json,os,re,stat,struct,tarfile,time,urllib.parse,urllib.request,zipfile
from pathlib import Path,PurePosixPath
M=1024*1024;G=1024*M
WIRE_CAP=2*G;EXPANDED_CAP=6*G;FILE_CAP=128*M;COUNT_CAP=500000
STREAM_CAP=EXPANDED_CAP+512*M
HOST_ROLES=("bazel","rules_cc","platforms","bazel_skylib")
TARGET_ROLES=("xla","llvm-raw","stablehlo","com_google_absl","rules_python","bazel_features","sdk34","cmake")
OPTIONAL=("rules_license","rules_java","rules_proto","host-python311")
LOCKS=[{"role":"xla","url":"https://github.com/openxla/xla/archive/df971129bd82e381954da0185b534220e21798a4.tar.gz","sha":"11e9a568320cf7e7d61819620fd369927527ecefb68d5d1154b1521456bbdb72","exact":None,"cap":536870912,"strip":"xla-df971129bd82e381954da0185b534220e21798a4","kind":"tar.gz","optional":False},{"role":"llvm-raw","url":"https://github.com/llvm/llvm-project/archive/f01e760c08365426de95f02dc2c2dc670eb47352.tar.gz","sha":"abd6f774f8580a9694dc847bd9ce624a4f3e8784543331a6255e2cc6967a6e41","exact":None,"cap":1073741824,"strip":"llvm-project-f01e760c08365426de95f02dc2c2dc670eb47352","kind":"tar.gz","optional":False},{"role":"stablehlo","url":"https://github.com/openxla/stablehlo/archive/cc46e08f6b07efbffb7ee8a493725db86741279e.zip","sha":"cba3932c3629f234669ae217cead380e34f7f06721a3ac0195f14c0f59cee962","exact":None,"cap":134217728,"strip":"stablehlo-cc46e08f6b07efbffb7ee8a493725db86741279e","kind":"zip","optional":False},{"role":"com_google_absl","url":"https://github.com/abseil/abseil-cpp/archive/fb3621f4f897824c0dbe0615fa94543df6192f30.tar.gz","sha":"0320586856674d16b0b7a4d4afb22151bdc798490bb7f295eddd8f6a62b46fea","exact":None,"cap":67108864,"strip":"abseil-cpp-fb3621f4f897824c0dbe0615fa94543df6192f30","kind":"tar.gz","optional":False},{"role":"bazel_skylib","url":"https://github.com/bazelbuild/bazel-skylib/releases/download/1.3.0/bazel-skylib-1.3.0.tar.gz","sha":"74d544d96f4a5bb630d465ca8bbcfe231e3594e5aae57e1edbf17a6eb3ca2506","exact":None,"cap":33554432,"strip":None,"kind":"tar.gz","optional":False},{"role":"rules_cc","url":"https://github.com/bazelbuild/rules_cc/releases/download/0.0.9/rules_cc-0.0.9.tar.gz","sha":"2037875b9a4456dce4a79d112a8ae885bbc4aad968e6587dca6e64f3a0900cdf","exact":None,"cap":33554432,"strip":"rules_cc-0.0.9","kind":"tar.gz","optional":False},{"role":"platforms","url":"https://github.com/bazelbuild/platforms/releases/download/0.0.8/platforms-0.0.8.tar.gz","sha":"8150406605389ececb6da07cbcb509d5637a3ab9a24bc69b1101531367d89d74","exact":None,"cap":33554432,"strip":None,"kind":"tar.gz","optional":False},{"role":"rules_python","url":"https://github.com/bazelbuild/rules_python/releases/download/0.39.0/rules_python-0.39.0.tar.gz","sha":"62ddebb766b4d6ddf1712f753dac5740bea072646f630eb9982caa09ad8a7687","exact":None,"cap":67108864,"strip":"rules_python-0.39.0","kind":"tar.gz","optional":False},{"role":"bazel_features","url":"https://github.com/bazel-contrib/bazel_features/releases/download/v1.25.0/bazel_features-v1.25.0.tar.gz","sha":"4fd9922d464686820ffd8fcefa28ccffa147f7cdc6b6ac0d8b07fde565c65d66","exact":None,"cap":33554432,"strip":"bazel_features-1.25.0","kind":"tar.gz","optional":False},{"role":"rules_license","url":"https://github.com/bazelbuild/rules_license/releases/download/0.0.7/rules_license-0.0.7.tar.gz","sha":"4531deccb913639c30e5c7512a054d5d875698daeb75d8cf90f284375fe7c360","exact":None,"cap":33554432,"strip":None,"kind":"tar.gz","optional":True},{"role":"rules_java","url":"https://github.com/bazelbuild/rules_java/releases/download/7.0.6/rules_java-7.0.6.tar.gz","sha":"e81e9deaae0d9d99ef3dd5f6c1b32338447fe16d5564155531ea4eb7ef38854b","exact":None,"cap":67108864,"strip":None,"kind":"tar.gz","optional":True},{"role":"rules_proto","url":"https://github.com/bazelbuild/rules_proto/archive/11bf7c25e666dd7ddacbcd4d4c4a9de7a25175f8.tar.gz","sha":"20b240eba17a36be4b0b22635aca63053913d5c1ee36e16be36499d167a2f533","exact":None,"cap":33554432,"strip":"rules_proto-11bf7c25e666dd7ddacbcd4d4c4a9de7a25175f8","kind":"tar.gz","optional":True},{"role":"host-python311","url":"https://github.com/indygreg/python-build-standalone/releases/download/20241016/cpython-3.11.10+20241016-x86_64-unknown-linux-gnu-install_only.tar.gz","sha":"8b50a442b04724a24c1eebb65a36a0c0e833d35374dbdf9c9470d8a97b164cd9","exact":None,"cap":134217728,"strip":"python","kind":"tar.gz","optional":True},{"role":"bazel","url":"https://github.com/bazelbuild/bazel/releases/download/7.4.1/bazel-7.4.1-linux-x86_64","sha":"c97f02133adce63f0c28678ac1f21d65fa8255c80429b588aeeba8a1fac6202b","exact":59580428,"cap":59580428,"strip":None,"kind":"executable","optional":False},{"role":"sdk34","url":"https://github.com/WebAssembly/wasi-sdk/releases/download/wasi-sdk-34/wasi-sdk-34.0-x86_64-linux.tar.gz","sha":"b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4","exact":192383077,"cap":192383077,"strip":"wasi-sdk-34.0-x86_64-linux","kind":"tar.gz","optional":False},{"role":"cmake","url":"https://github.com/Kitware/CMake/releases/download/v3.31.10/cmake-3.31.10-linux-x86_64.tar.gz","sha":"3cb3dd247b6a1de2d0f4b20c6fd4326c9024e894cebc9dc8699758887e566ca7","exact":55010952,"cap":55010952,"strip":"cmake-3.31.10-linux-x86_64","kind":"tar.gz","optional":False}]
ROLE_EXPANDED_CAP={"xla":2*G,"llvm-raw":4*G,"stablehlo":512*M,"com_google_absl":256*M,
 "bazel_skylib":128*M,"rules_cc":128*M,"platforms":64*M,"rules_python":256*M,"bazel_features":128*M,
 "rules_license":128*M,"rules_java":256*M,"rules_proto":128*M,"host-python311":512*M,"sdk34":2*G,"cmake":512*M}
ROLE_ENTRY_CAP={"llvm-raw":400000,"xla":100000,"sdk34":100000,"stablehlo":100000,"cmake":20000}
HOSTS={"github.com","codeload.github.com","release-assets.githubusercontent.com","objects.githubusercontent.com",
       "github-releases.githubusercontent.com"}
class Hold(Exception):pass
def need(ok,code):
    if not ok:raise Hold(code)
def tick(d):
    need(type(d) is int and time.monotonic_ns()<=d,"material-deadline")
def identity(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def verify_url(url):
    p=urllib.parse.urlsplit(url)
    need(p.scheme=="https" and p.hostname in HOSTS and not p.username and not p.password and p.port in (None,443),
         "material-url")
def exact_header(headers,row):
    cl=headers.get_all("Content-Length") or [];te=headers.get_all("Transfer-Encoding") or [];ce=headers.get_all("Content-Encoding") or []
    need(len(cl)<=1 and len(te)<=1 and len(ce)<=1 and not(cl and te),"material-length")
    if te:need(te[0].lower().strip()=="chunked","material-length")
    if ce:need(ce[0].lower().strip()=="identity","material-encoding")
    ct=headers.get_all("Content-Type") or []
    need(len(ct)<=1 and (not ct or ct[0].split(";",1)[0].strip().lower() not in ("text/html","application/json")),"material-content")
    if not cl:return None
    need(re.fullmatch(r"[1-9][0-9]{0,17}",cl[0]),"material-length")
    n=int(cl[0]);need(n<=row["cap"] and (row["exact"] is None or n==row["exact"]),"material-length")
    return n
def download_one(row,path,usage,guard,d):
    need(row in LOCKS and not os.path.lexists(path),"material-fresh")
    verify_url(row["url"]);tick(d);guard()
    h=hashlib.sha256();n=0
    class Redirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl):
            verify_url(newurl)
            return super().redirect_request(req,fp,code,msg,headers,newurl)
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}),Redirect())
    request=urllib.request.Request(row["url"],headers={"Accept-Encoding":"identity"})
    with op.open(request,timeout=5) as r,path.open("xb") as f:
        verify_url(r.geturl());declared=exact_header(r.headers,row)
        limit=row["cap"] if declared is None else declared
        while n<limit:
            tick(d);take=min(M,limit-n);b=r.read(take)
            need(type(b) is bytes and len(b)<=take,"material-wire")
            if not b:break
            n+=len(b);usage["wire"]+=len(b);need(usage["wire"]<=WIRE_CAP,"material-wire")
            h.update(b);need(f.write(b)==len(b),"material-write");guard()
        need(declared is not None or n<row["cap"],"material-wire")
    need(n>0 and (declared is None or n==declared) and
         (row["exact"] is None or n==row["exact"]) and h.hexdigest()==row["sha"],"material-archive-pin")
    s=path.lstat();need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size==n,"material-archive-pin")
    if row["kind"]=="executable":path.chmod(0o500);s=path.lstat()
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC);j=hashlib.sha256();m=0
    with os.fdopen(fd,"rb") as f:
        need(identity(os.fstat(f.fileno()))==identity(s),"material-archive-pin")
        while True:
            tick(d);b=f.read(M)
            if not b:break
            m+=len(b);need(m<=n,"material-archive-pin");j.update(b);guard()
        need(m==n and j.hexdigest()==row["sha"] and identity(os.fstat(f.fileno()))==identity(path.lstat())==identity(s),"material-archive-pin")
    return {"role":row["role"],"pin":[n,h.hexdigest()],"stat9":identity(s)}
def safe_rel(name,strip):
    need(type(name) is str and name and "\0" not in name and "\\" not in name and ":" not in name and
         not name.startswith("/") and len(name.encode("utf-8"))<4096,"material-path")
    if name in (".","./"):
        need(strip is None,"material-prefix");return ()
    if name.startswith("./"):name=name[2:]
    raw=name.rstrip("/").split("/")
    need(all(v not in ("",".","..") and len(v.encode("utf-8"))<=255 for v in raw) and len(raw)<=64,"material-path")
    parts=tuple(raw)
    if strip is not None:
        need(parts and parts[0]==strip,"material-prefix");parts=parts[1:]
    return parts
def link_target(rel,target,hard=False,strip=None):
    need(type(target) is str and target and not target.startswith("/") and "\0" not in target and "\\" not in target and ":" not in target,
         "material-link")
    if hard:return safe_rel(target,strip)
    x=list(rel[:-1])
    for p in target.split("/"):
        if p in ("","."):continue
        if p=="..":need(bool(x),"material-link");x.pop()
        else:need(len(p.encode("utf-8"))<=255,"material-link");x.append(p)
    need(x and len(x)<=64,"material-link");return tuple(x)
def bounded_counts(usage):
    need(usage["entries"]+usage["implicitDirs"]<=COUNT_CAP and
         usage["entries"]+usage["implicitDirs"]-usage.get("roleEntryStart",0)<=usage.get("roleEntryCap",COUNT_CAP) and
         usage["expanded"]<=EXPANDED_CAP and usage["expanded"]-usage.get("roleExpandedStart",0)<=usage.get("roleExpandedCap",EXPANDED_CAP),
         "material-expanded-or-entry-cap")
def ensure_real_parents(root,rel,usage):
    q=root
    for n in rel[:-1]:
        q=q/n
        if not os.path.lexists(q):
            usage["implicitDirs"]+=1;bounded_counts(usage)
            q.mkdir(mode=0o700)
        need(q.is_dir() and not q.is_symlink() and q.resolve(strict=True)==q,"material-path")
    return root.joinpath(*rel)
def write_regular(root,rel,reader,n,mode,usage,guard,d,filecap=FILE_CAP):
    need(0<=n<=filecap and usage["expanded"]+n<=EXPANDED_CAP and
         usage["expanded"]+n-usage.get("roleExpandedStart",0)<=usage.get("roleExpandedCap",EXPANDED_CAP),"material-expanded")
    path=ensure_real_parents(root,rel,usage);need(not os.path.lexists(path),"material-path")
    h=hashlib.sha256();written=0
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o700 if mode&0o111 else 0o600)
    with os.fdopen(fd,"wb") as out:
        while written<n:
            tick(d);take=min(M,n-written);b=reader.read(take)
            need(type(b) is bytes and 0<len(b)<=take,"material-member-short")
            written+=len(b);usage["expanded"]+=len(b);bounded_counts(usage)
            h.update(b);need(out.write(b)==len(b),"material-write");guard()
        need(reader.read(1)==b"","material-member-size")
    s=path.lstat();need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size==n,"material-member-size")
    return [n,h.hexdigest()]
class ExpandedStream:
    # Bound actual gzip-decompressed tar bytes, including metadata/padding.
    # The exact caps are not a continuous filesystem allocation guarantee.
    def __init__(self,base,usage,d):self.base=base;self.usage=usage;self.d=d
    def read(self,n):
        tick(self.d);need(type(n) is int and 0<=n<=M,"material-stream")
        b=self.base.read(n);self.usage["stream"]+=len(b)
        need(len(b)<=n and self.usage["stream"]<=STREAM_CAP,"material-stream")
        return b
def add_entry(state,rel,kind,usage):
    usage["entries"]+=1;bounded_counts(usage);need(rel not in state,"material-entry")
    state[rel]=kind
def extract_tar(row,archive,root,usage,guard,d):
    root.mkdir(mode=0o700);records={};dirs=set();files={};links={};root_seen=False
    fcap=512*M if row["role"]=="sdk34" else FILE_CAP
    fd=os.open(archive,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as raw,gzip.GzipFile(fileobj=raw) as gz:
        initial=identity(os.fstat(raw.fileno()));need(initial==identity(archive.lstat()),"material-archive-pin")
        stream=ExpandedStream(gz,usage,d)
        with tarfile.open(fileobj=stream,mode="r|",bufsize=10240) as tf:
            for m in tf:
                tick(d);rel=safe_rel(m.name,row["strip"])
                if not rel:
                    need(m.isdir() and not root_seen,"material-prefix");root_seen=True;continue
                need(not getattr(m,"sparse",None) and not (m.mode&0o7000) and 0<=m.size<=fcap,"material-member")
                if m.isdir():
                    add_entry(records,rel,"dir",usage);p=ensure_real_parents(root,rel,usage)
                    if not os.path.lexists(p):p.mkdir(mode=0o700)
                    need(p.is_dir() and not p.is_symlink(),"material-path");dirs.add(rel)
                elif m.isreg():
                    add_entry(records,rel,"file",usage);r=tf.extractfile(m);need(r is not None,"material-member")
                    with r:files[rel]=write_regular(root,rel,r,m.size,m.mode,usage,guard,d,fcap)
                elif m.issym() or m.islnk():
                    need(m.size==0,"material-link");add_entry(records,rel,"link",usage)
                    links[rel]=(m.issym(),m.linkname,link_target(rel,m.linkname,m.islnk(),row["strip"]))
                else:raise Hold("material-member-kind")
        # Stock tar may pad after EOA. Do not silently stop logical cap
        # accounting at tar EOF; all remaining decompressed bytes bounded.
        while True:
            tail=stream.read(M)
            if not tail:break
            need(not any(tail),"material-stream-trailing")
        need(initial==identity(os.fstat(raw.fileno()))==identity(archive.lstat()),"material-archive-pin")
    return finish_tree(root,records,dirs,files,links,usage,guard,d,row["role"] in HOST_ROLES)
def extract_zip(row,archive,root,usage,guard,d):
    # Exact authenticated archive, bounded non-ZIP64 central directory
    # before Python builds its metadata table.
    size=archive.lstat().st_size
    with archive.open("rb") as f:
        n=min(size,65557);f.seek(size-n);tail=f.read(n);p=tail.rfind(b"PK\x05\x06")
    need(p>=0 and p+22<=len(tail),"material-zip")
    _,a,b,c,e,cd,off,comment=struct.unpack_from("<4s4H2LH",tail,p)
    need(a==b==0 and c==e and 0<e<=COUNT_CAP and cd<=16*M and off+cd<=size-n+p and p+22+comment==len(tail),
         "material-zip")
    root.mkdir(mode=0o700);records={};dirs=set();files={};links={};root_seen=False
    fd=os.open(archive,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f,zipfile.ZipFile(f) as z:
        initial=identity(os.fstat(f.fileno()));need(initial==identity(archive.lstat()),"material-archive-pin")
        infos=z.infolist();need(len(infos)==e,"material-zip")
        for m in infos:
            tick(d);rel=safe_rel(m.filename,row["strip"])
            if not rel:need(m.is_dir() and not root_seen,"material-prefix");root_seen=True;continue
            mode=m.external_attr>>16;kind=stat.S_IFMT(mode)
            need(not (mode&0o7000) and not m.flag_bits&1 and m.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED) and
                 0<=m.file_size<=FILE_CAP,"material-zip")
            if m.is_dir():
                need(kind in (0,stat.S_IFDIR),"material-zip");add_entry(records,rel,"dir",usage)
                q=ensure_real_parents(root,rel,usage)
                if not os.path.lexists(q):q.mkdir(mode=0o700)
                need(q.is_dir() and not q.is_symlink(),"material-path");dirs.add(rel)
            elif kind==stat.S_IFLNK:
                need(m.file_size<4096,"material-link");add_entry(records,rel,"link",usage)
                with z.open(m) as r:b=r.read(4097)
                need(len(b)==m.file_size,"material-link");v=b.decode("utf-8","strict")
                links[rel]=(True,v,link_target(rel,v))
            else:
                need(kind in (0,stat.S_IFREG),"material-zip");add_entry(records,rel,"file",usage)
                with z.open(m) as r:files[rel]=write_regular(root,rel,r,m.file_size,mode,usage,guard,d)
        need(initial==identity(os.fstat(f.fileno()))==identity(archive.lstat()),"material-archive-pin")
    return finish_tree(root,records,dirs,files,links,usage,guard,d,row["role"] in HOST_ROLES)
def finish_tree(root,records,dirs,files,links,usage,guard,d,seal_host=False):
    # Defer all links until regular/dir extraction complete. No subsequent
    # data extraction through an archive-created symlink. Hardlink entries
    # retain the exact authenticated regular inode and charge logical bytes per name.
    for rel,(symbolic,raw,target) in sorted(links.items()):
        tick(d);path=ensure_real_parents(root,rel,usage);need(not os.path.lexists(path),"material-link")
        if symbolic:
            need(target in files or target in dirs or target in links or root.joinpath(*target).is_dir(),"material-link")
            path.symlink_to(raw)
        else:
            need(target in files,"material-link")
            src=root.joinpath(*target);need(src.resolve(strict=True)==src,"material-link")
            a=src.lstat();need(stat.S_ISREG(a.st_mode) and a.st_size==files[target][0],"material-link")
            usage["expanded"]+=a.st_size;bounded_counts(usage)
            os.link(src,path,follow_symlinks=False);b=path.lstat();c=src.lstat()
            need((a.st_dev,a.st_ino,a.st_size)==(b.st_dev,b.st_ino,b.st_size)==(c.st_dev,c.st_ino,c.st_size) and b.st_nlink==c.st_nlink==a.st_nlink+1,"material-link")
            files[rel]=files[target];guard()
    for rel,(symbolic,raw,target) in links.items():
        if symbolic:
            q=root.joinpath(*rel);resolved=q.resolve(strict=True)
            need(q.is_symlink() and os.readlink(q)==raw and resolved.is_relative_to(root),"material-link")
    # Exact full authenticated archive pin + ordered materialized file hashes
    # and link names; later reviewed patch/overlay and complete sealed current
    # tree stat/hash are separate prerequisites.
    tick(d);guard()
    h=hashlib.sha256()
    for p in sorted(records):
        h.update((json.dumps([p,records[p],files.get(p),links.get(p)],ensure_ascii=True,separators=(",",":"))+"\n").encode("ascii"))
    result={"actualExtractedArchiveFileCount":len(files),"actualArchiveMemberCount":len(records),
            "actualArchiveTreeProjectionSHA256":h.hexdigest(),"actualSourceArchiveTreeNotFinalOverlay":True}
    if seal_host:result["actualSealedAcquiredHostMaterialTree"]=seal_host_archive(root,records,files,links,d)
    return result
def exact_material_tree(root,d,expected=None,seal=False):
    # Shared canonical authenticated host-source tree projection; read-only
    # modes discourage incidental writes, not hostile-writer exclusion.
    need(root.is_absolute() and root.resolve(strict=True)==root and root.is_dir(),"material-tree-root")
    h=hashlib.sha256();count=dirs_count=total=projection_bytes=0
    observed=set();inodes={}
    def charge(row):
        nonlocal projection_bytes
        b=json.dumps(row,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii");projection_bytes+=len(b);h.update(b)
    def walk(p,rel):
        nonlocal count,dirs_count,total
        tick(d);a=p.lstat();need(stat.S_ISDIR(a.st_mode) and p.resolve(strict=True)==p,"material-tree-dir")
        dirs_count+=1;need(count+dirs_count<=20000,"material-tree-cap")
        names=[]
        with os.scandir(p) as e:
            for x in e:
                need(x.name not in (".","..") and 0<len(x.name.encode("utf8"))<=255 and "/" not in x.name and "\\" not in x.name,"material-tree-path")
                names.append(x.name);need(len(names)<=20000,"material-tree-cap")
        observed.add(tuple(rel))
        if expected is not None:need(expected.get(tuple(rel))==('dir',None),'material-tree-archive-roster')
        if not seal:
            need(not a.st_mode&0o222,'material-tree-unsealed');charge(["dir",rel,identity(a)])
        for n in sorted(names):
            tick(d);q=p/n;r=rel+[n];s=q.lstat()
            if stat.S_ISDIR(s.st_mode):walk(q,r)
            elif stat.S_ISREG(s.st_mode):
                need(q.resolve(strict=True)==q and 0<=s.st_size<=FILE_CAP,"material-tree-file")
                fd=os.open(q,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
                with os.fdopen(fd,"rb") as f:
                    need(identity(s)==identity(os.fstat(f.fileno())),"material-tree-rejoin")
                    hh=hashlib.sha256();size=0
                    while True:
                        tick(d);part=f.read(M)
                        if not part:break
                        size+=len(part);need(size<=FILE_CAP and total+size<=512*M,"material-tree-cap");hh.update(part)
                    need(size==s.st_size and identity(s)==identity(os.fstat(f.fileno()))==identity(q.lstat()),"material-tree-rejoin")
                    fp=[size,hh.hexdigest()]
                    if expected is not None:need(expected.get(tuple(r))==("file",fp),"material-tree-archive-roster")
                    if seal:
                        os.fchmod(f.fileno(),0o500 if s.st_mode&0o111 else 0o400);s=os.fstat(f.fileno())
                        need(identity(s)==identity(q.lstat()),"material-tree-rejoin")
                    else:need(not s.st_mode&0o222,"material-tree-unsealed")
                b={"pin":fp,"stat9":identity(s)};count+=1;total+=size
                observed.add(tuple(r));inodes[tuple(r)]=(s.st_dev,s.st_ino)
                need(count+dirs_count<=20000 and total<=512*M,"material-tree-cap")
                if not seal:charge(["file",r,b])
            elif stat.S_ISLNK(s.st_mode):
                v=os.readlink(q);t=q.resolve(strict=True);need(not Path(v).is_absolute() and t.is_relative_to(root) and identity(s)==identity(q.lstat()),"material-tree-link")
                if expected is not None:need(expected.get(tuple(r))==("link",v),"material-tree-archive-roster")
                observed.add(tuple(r));count+=1;need(count+dirs_count<=20000,"material-tree-cap")
                if not seal:charge(["link",r,v,identity(s)])
            else:raise Hold("material-tree-type")
        after=[]
        with os.scandir(p) as e:
            for x in e:after.append(x.name);need(len(after)<=20000,"material-tree-cap")
        need(identity(a)==identity(p.lstat()) and p.resolve(strict=True)==p and set(after)==set(names),"material-tree-rejoin")
        if seal:
            fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
            try:
                need(identity(a)==identity(os.fstat(fd)),"material-tree-rejoin")
                os.fchmod(fd,0o500);need(identity(os.fstat(fd))==identity(p.lstat()),"material-tree-rejoin")
            finally:os.close(fd)
    walk(root,[]);tick(d)
    if expected is not None:need(observed==set(expected),"material-tree-archive-roster")
    return {"actualRootStat9":identity(root.lstat()),"actualMaterializedTreePin":[projection_bytes,h.hexdigest()],
            "actualMaterializedPublicSourceVerified":not seal,"actualFileRows":count,"actualDirectoryRows":dirs_count,
            "actualLogicalFileBytes":total},inodes
def seal_host_archive(root,records,files,links,d):
    expected={():("dir",None)}
    for rel,kind in records.items():
        for k in range(1,len(rel)):
            p=rel[:k];need(expected.get(p,("dir",None))==("dir",None),"material-tree-archive-roster")
            expected[p]=("dir",None)
        row=("dir",None) if kind=="dir" else (("file",files[rel]) if rel in files else ("link",links[rel][1]))
        need(rel not in expected or expected[rel]==row,"material-tree-archive-roster");expected[rel]=row
    exact_material_tree(root,d,expected,True)
    proof,inodes=exact_material_tree(root,d,expected,False)
    for rel,(symbolic,raw,target) in links.items():
        if not symbolic:need(inodes[rel]==inodes[target],"material-tree-hardlink-rejoin")
    return proof
def acquire_once(root,include_target,optional,guard,d):
    need(type(include_target) is bool and type(optional) is tuple and set(optional)<=set(OPTIONAL) and
         len(optional)==len(set(optional)) and (include_target or not optional) and not os.path.lexists(root),
         "material-roster")
    roles=HOST_ROLES+(TARGET_ROLES+optional if include_target else ())
    root.mkdir(mode=0o700);usage={"wire":0,"expanded":0,"entries":0,"implicitDirs":0,"stream":0};records={}
    for role in roles:
        tick(d);row=next(x for x in LOCKS if x["role"]==role);path=root/(role+".archive")
        proof=download_one(row,path,usage,guard,d)
        if row["kind"]!="executable":
            usage["roleExpandedStart"]=usage["expanded"];usage["roleExpandedCap"]=ROLE_EXPANDED_CAP[role]
            usage["roleEntryStart"]=usage["entries"]+usage["implicitDirs"];usage["roleEntryCap"]=ROLE_ENTRY_CAP.get(role,20000)
            dst=root/role
            proof.update((extract_tar if row["kind"]=="tar.gz" else extract_zip)(row,path,dst,usage,guard,d))
            need(identity(path.lstat())==proof["stat9"],"material-archive-pin")
        records[role]=proof
    guard();tick(d)
    return {"actualOneAcquisitionPerRole":True,"actualArchiveRoles":records,
            "actualWireBytes":usage["wire"],"actualExpandedFileBytes":usage["expanded"],
            "actualExpandedTarStreamBytes":usage["stream"],"actualArchiveEntryCount":usage["entries"],
            "actualImplicitDirectoryCount":usage["implicitDirs"],
            "actualFullTargetOverlayAndGeneratedConfigSeparateH":include_target,
            "actualNoCompilerOrRepositoryFetchOrTargetGuestByAcquisition":True}
