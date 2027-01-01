#!/usr/bin/env python3
"""Source-only exact bounded self-extract Bazel ZIP installation precharge.

Stock ijar deflate actual-size handling does not prove central declaration.
This independently streams and hashes the actual selected archive prefix,
checks local/central framing and actual CRC/size, and derives a logical-byte
manifest. No extraction, installation, subprocess, filesystem mutation, or
continuous physical disk quota claim.
"""
import hashlib
import os
import stat
import struct
import zlib
from pathlib import Path

OFFICIAL_BAZEL=[59580428,"c97f02133adce63f0c28678ac1f21d65fa8255c80429b588aeeba8a1fac6202b"]
MAX_CENTRAL=16*1024*1024
MAX_MEMBERS=20000
MAX_MEMBER=256*1024*1024
MAX_INSTALL=768*1024*1024
CHUNK=1024*1024
MAX_NAME=4096
MAX_EXTRA=65535
KEY="install_base_key"
class Hold(Exception):pass
def need(c,code):
    if not c:raise Hold(code)
def exact(f,n):
    need(type(n) is int and 0<=n<=MAX_CENTRAL,"read-bound")
    b=f.read(n);need(len(b)==n,"archive-truncated");return b
def at(f,p,n,size):
    need(type(p) is int and 0<=p<=size and n<=size-p,"archive-offset")
    f.seek(p);return exact(f,n)
def safe_name(raw):
    need(0<len(raw)<MAX_NAME and all(32<=x<=126 for x in raw),"archive-name-ascii")
    s=raw.decode("ascii");is_dir=s.endswith("/")
    path=s[:-1] if is_dir else s
    parts=path.split("/")
    need(path and not path.startswith("/") and "\\" not in path and ":" not in path and
         len(parts)<=32 and all(t not in ("",".","..") for t in parts),"archive-name-path")
    return path,is_dir
def extras(raw):
    need(len(raw)<=MAX_EXTRA,"archive-extra-cap")
    p=0;seen=set()
    while p<len(raw):
        need(p+4<=len(raw),"archive-extra-framing")
        kind,n=struct.unpack_from("<HH",raw,p);p+=4
        need(kind!=1 and kind not in seen and p+n<=len(raw),"archive-extra-framing")
        seen.add(kind);p+=n
    need(p==len(raw),"archive-extra-framing")
def flag_ok(flags,method):
    # Deflate level hint bits, a data descriptor and UTF-8 name marker only.
    need(flags & ~(2|4|8|0x800)==0 and method in (0,8) and
         (method==8 or flags & (2|4)==0),"archive-compression-flags")
def _official_store2_flag_ok(flags,method):
    # Exact release-only observation: method STORE (0), numeric flags 2,
    # and no other combination newly accepted. Generic parser stays strict.
    if method==0 and flags==2:return
    flag_ok(flags,method)
def _central(f,size,flag_check):
    tail_at=max(0,size-(65535+22))
    tail=at(f,tail_at,size-tail_at,size)
    candidates=[];i=0
    while True:
        i=tail.find(b"PK\x05\x06",i)
        if i<0:break
        if i+22<=len(tail):
            vals=struct.unpack_from("<4s4H2LH",tail,i)
            sig,disk,cd_disk,ndisk,n,cd_size,cd_offset,comment=vals
            if i+22+comment==len(tail):
                candidates.append((tail_at+i,disk,cd_disk,ndisk,n,cd_size,cd_offset))
        i+=1
    need(len(candidates)==1,"archive-eocd")
    end,disk,cd_disk,ndisk,n,cd_size,cd_offset=candidates[0]
    need(disk==0 and cd_disk==0 and 0<n==ndisk<=MAX_MEMBERS and
         0<cd_size<=MAX_CENTRAL and cd_offset!=0xffffffff and n!=0xffff,
         "archive-multidisk-or-zip64")
    start=end-cd_size;prefix=start-cd_offset
    need(start>=0 and prefix>=0,"archive-central-offset")
    data=at(f,start,cd_size,size);p=0;rows=[];known={}
    for _ in range(n):
        need(p+46<=len(data),"archive-central-header")
        (sig,made,ver,flags,method,tm,dt,crc,cs,us,nn,ne,nc,ds,ia,ea,offset)=\
            struct.unpack_from("<4s6H3L5H2L",data,p)
        need(sig==b"PK\x01\x02" and ds==0 and
             all(x!=0xffffffff for x in (cs,us,offset)),"archive-central-header")
        p+=46
        need(0<nn<=MAX_NAME and ne<=MAX_EXTRA and p+nn+ne+nc<=len(data),"archive-central-name")
        rawname=data[p:p+nn];extra=data[p+nn:p+nn+ne];p+=nn+ne+nc
        path,is_dir=safe_name(rawname);extras(extra);flag_check(flags,method)
        need(path not in known,"archive-duplicate-path")
        mode=(ea>>16)&0xffff
        kind=stat.S_IFMT(mode)
        # Stock callbacks skip directory attributes as well as trailing slash;
        # reject inconsistent directory declarations rather than differing
        # from the genuine stock prefix or allowing a truncated PATH_MAX name.
        need(is_dir or (kind!=stat.S_IFDIR and ea&0x10==0),"archive-directory-attribute")
        need(kind in ((0,stat.S_IFDIR) if is_dir else (0,stat.S_IFREG)),
             "archive-special-or-symlink")
        if is_dir:
            need(cs==0 and us==0 and crc==0,"archive-directory-data")
        else:
            need(cs<=size and us<=MAX_MEMBER and (method!=0 or cs==us),
                 "archive-member-declared-cap")
        known[path]=is_dir
        rows.append({"path":path,"isDir":is_dir,"name":rawname,"flags":flags,"method":method,
                     "crc":crc,"compressed":cs,"declared":us,"offset":prefix+offset})
    need(p==len(data),"archive-central-trailing")
    for path in known:
        parts=path.split("/")
        for i in range(1,len(parts)):
            parent="/".join(parts[:i])
            need(parent not in known or known[parent],"archive-file-dir-conflict")
    return rows,prefix,start
def central(f,size):
    return _central(f,size,flag_ok)
def local(f,row,prefix,cd_start,size):
    p=row["offset"]
    need(prefix<=p<cd_start,"archive-local-offset")
    data=at(f,p,30,size)
    sig,ver,flags,method,tm,dt,crc,cs,us,nn,ne=struct.unpack("<4s5H3L2H",data)
    need(sig==b"PK\x03\x04" and flags==row["flags"] and method==row["method"] and
         nn==len(row["name"]) and ne<=MAX_EXTRA,"archive-local-header")
    nm=at(f,p+30,nn,size);ex=at(f,p+30+nn,ne,size)
    need(nm==row["name"],"archive-local-name")
    extras(ex)
    if flags&8:
        need(crc in (0,row["crc"]) and cs in (0,row["compressed"]) and us in (0,row["declared"]),
             "archive-local-sizes")
    else:
        need((crc,cs,us)==(row["crc"],row["compressed"],row["declared"]),
             "archive-local-sizes")
    begin=p+30+nn+ne;end=begin+row["compressed"]
    if flags&8:
        first=at(f,end,4,size)
        if first==b"PK\x07\x08":
            end+=4
        data=at(f,end,12,size)
        need(struct.unpack("<3L",data)==(row["crc"],row["compressed"],row["declared"]),
             "archive-data-descriptor")
        end+=12
    need(p<begin<=end<=cd_start,"archive-local-span")
    return begin,end
def actual_member(f,row,begin):
    need(not row["isDir"],"archive-member-type")
    f.seek(begin);remaining=row["compressed"];total=0;crc=0;digest=hashlib.sha256()
    d=zlib.decompressobj(-15) if row["method"]==8 else None
    def emit(b):
        nonlocal total,crc
        total+=len(b)
        # Stop even before decompression completion on any excess actual byte.
        need(total<=row["declared"]<=MAX_MEMBER,"archive-actual-member-cap")
        crc=zlib.crc32(b,crc);digest.update(b)
    while remaining:
        n=min(CHUNK,remaining);chunk=exact(f,n);remaining-=n
        if d is None:
            emit(chunk);continue
        pending=chunk
        while pending:
            prior=len(pending)
            out=d.decompress(pending,CHUNK);emit(out)
            pending=d.unconsumed_tail
            need(not d.unused_data and (len(pending)<prior or len(out)>0),
                 "archive-deflate-boundary")
        if d.eof:
            need(remaining==0,"archive-deflate-trailing")
    if d is not None:
        # Never call unbounded flush(); bounded empty-input drains only.
        while not d.eof:
            b=d.decompress(b"",CHUNK)
            need(b,"archive-deflate-incomplete");emit(b)
        need(not d.unused_data and not d.unconsumed_tail,"archive-deflate-boundary")
    need(total==row["declared"] and (crc&0xffffffff)==row["crc"],
         "archive-actual-size-crc")
    return total,digest.hexdigest()
def _parse_install(f,size,central_reader):
    rows,prefix,cd_start=central_reader(f,size)
    spans=[];starts={}
    for row in rows:
        begin,end=local(f,row,prefix,cd_start,size)
        spans.append((row["offset"],end));starts[row["path"]]=begin
    ordered=sorted(spans)
    for i,(a,b) in enumerate(ordered):
        need(a<b and (i==0 or ordered[i-1][1]<=a),"archive-overlap")
    keys=[i for i,r in enumerate(rows) if r["path"]==KEY and not r["isDir"]]
    need(len(keys)==1,"archive-install-key")
    stop=keys[0]
    members=[];directories=set();total=0;declared_total=0
    # Exact stock central order, directory entries skipped, stop at key.
    for row in rows[:stop+1]:
        if row["isDir"]:continue
        declared_total+=row["declared"]
        need(declared_total<=MAX_INSTALL,"archive-install-declared-cap")
        n,sha=actual_member(f,row,starts[row["path"]])
        total+=n;need(total<=MAX_INSTALL,"archive-install-actual-cap")
        parts=row["path"].split("/")
        for i in range(1,len(parts)):
            directories.add("/".join(parts[:i]))
        members.append({"path":row["path"],"bytes":n,"sha256":sha})
    need(members and members[-1]["path"]==KEY and total==declared_total,
         "archive-install-prefix")
    return {"status":"GO-exact-streamed-install-prefix-only",
            "archiveCentralEntries":len(rows),"archiveSelfExtractPrefixBytes":prefix,
            "actualSelectedInstallFiles":len(members),
            "actualSelectedLogicalDirectoryCount":len(directories),
            "actualSelectedLogicalBytes":total,
            "actualIgnoredSuffixEntries":len(rows)-stop-1,
            "actualDirectoryEntriesSkippedInPrefix":sum(r["isDir"] for r in rows[:stop+1]),
            "actualInstallMemberRows":members,
            "actualAllSelectedDeclaredAndStreamedSizesAndCRCExact":True,
            "actualNoSymlinkOrTraversalOrOverlap":True,
            "actualNoExtractionOrContinuousDiskQuotaClaim":True}
def parse_install(f,size):
    # Public general parsing retains the original strict flag policy.
    return _parse_install(f,size,central)
def inspect_official_bazel(path):
    # Exact public binary supplied by separately approved acquisition. Pin
    # and parse the same descriptor, bounded by official full release size.
    path=Path(path)
    st=path.lstat()
    def ident(x):return (x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
    need(stat.S_ISREG(st.st_mode) and st.st_size==OFFICIAL_BAZEL[0],"official-binary-size")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    with os.fdopen(fd,"rb") as f:
        need(ident(st)==ident(os.fstat(f.fileno())),"official-binary-rejoin")
        d=hashlib.sha256();n=0
        for b in iter(lambda:f.read(CHUNK),b""):
            n+=len(b);need(n<=OFFICIAL_BAZEL[0],"official-binary-size");d.update(b)
        pin=[n,d.hexdigest()]
        need(pin==OFFICIAL_BAZEL,"official-binary-hash")
        need(ident(st)==ident(os.fstat(f.fileno()))==ident(path.lstat()),
             "official-binary-rejoin")
        # Only this exact authenticated descriptor path reaches the narrow
        # release-specific STORE2 rule. Same local equality/size, descriptor,
        # streamed CRC, overlap and old logical precharge checks follow.
        result=_parse_install(f,n,lambda q,size:_central(q,size,_official_store2_flag_ok))
        need(ident(st)==ident(os.fstat(f.fileno()))==ident(path.lstat()),
             "official-binary-rejoin")
    result["actualOfficialBazelPin"]=pin
    return result
