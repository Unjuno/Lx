#!/usr/bin/env python3
"""Official Bazel 7.4.1 exact binary archive-header flags observation only.

Old install ZIP precharge stays unchanged. This derivative intentionally
classifies numeric fields rather than applying its early flag rejection;
it cannot extract, inflate, install, invoke Bazel or grant admission.
Full binary SHA and bounded ZIP directory tail are wire reads. No targeted
member payload/descriptor parsing or decompression; header metadata only.
"""
import collections,hashlib,json,os,stat,struct,time
from pathlib import Path
from inspect_official_bazel_install_zip import (OFFICIAL_BAZEL,MAX_MEMBERS,MAX_CENTRAL,MAX_MEMBER,MAX_NAME,MAX_EXTRA,CHUNK,KEY,
                                               need,Hold,at,safe_name,extras)
M=1024*1024;ALLOWED=2|4|8|0x800;MAX_GROUPS=256
METADATA_H_CODES=frozenset(["archive-central-header","archive-central-name","archive-central-offset","archive-central-trailing","archive-diagnostic-deadline","archive-diagnostic-group-cap","archive-diagnostic-numeric","archive-directory-attribute","archive-directory-data","archive-duplicate-path","archive-eocd","archive-file-dir-conflict","archive-install-key","archive-local-header","archive-local-name","archive-local-offset","archive-local-span","archive-member-declared-cap","archive-multidisk-or-zip64","archive-overlap","archive-special-or-symlink","official-binary-hash","official-binary-rejoin","official-binary-size"])
def tick(d):need(type(d)is int and time.monotonic_ns()<=d,"archive-diagnostic-deadline")
def ident(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def old_reasons(flags,method):
    need(type(flags)is int and 0<=flags<=65535 and type(method)is int and 0<=method<=65535,"archive-diagnostic-numeric")
    return (flags&~ALLOWED,method not in (0,8),method!=8 and bool(flags&6))
def category(row):
    p=row["path"]
    if row["isDir"]:return "directory"
    if p==KEY:return "install-key"
    if p=="A-server.jar":return "server-jar"
    if p.startswith("embedded_tools/"):return "embedded-tools"
    if p.startswith("platforms/"):return "platforms"
    if p.startswith("rules_java/"):return "rules-java"
    if p in ("process-wrapper","build-runfiles","linux-sandbox","daemonize","xcode-locator"):return "native-tool"
    return "other-public-entry"
def observe_central(f,size,d,guard,on_first):
    tick(d);guard();tail_at=max(0,size-(65535+22))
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
    tick(d);guard();data=at(f,start,cd_size,size);p=0;rows=[];known={};first_seen=False;key_seen=False
    for i in range(n):
        tick(d)
        if i%128==0:guard()
        need(p+46<=len(data),"archive-central-header")
        (sig,made,ver,flags,method,tm,dt,crc,cs,us,nn,ne,nc,ds,ia,ea,offset)=\
            struct.unpack_from("<4s6H3L5H2L",data,p)
        need(sig==b"PK\x01\x02" and ds==0 and
             all(x!=0xffffffff for x in (cs,us,offset)),"archive-central-header")
        p+=46
        need(0<nn<=MAX_NAME and ne<=MAX_EXTRA and p+nn+ne+nc<=len(data),"archive-central-name")
        rawname=data[p:p+nn];extra=data[p+nn:p+nn+ne];p+=nn+ne+nc
        path,is_dir=safe_name(rawname);extras(extra) # observation only, not admission
        row={"path":path,"isDir":is_dir,"name":rawname,"flags":flags,"method":method,
             "crc":crc,"compressed":cs,"declared":us,"offset":prefix+offset}
        if not first_seen and any(old_reasons(flags,method)):
            on_first(i,row,prefix,start,"after-key-provisional" if key_seen else "before-or-at-key-provisional")
            first_seen=True
        if path==KEY and not is_dir:key_seen=True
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
        tick(d)
        parts=path.split("/")
        for i in range(1,len(parts)):
            parent="/".join(parts[:i])
            need(parent not in known or known[parent],"archive-file-dir-conflict")
    return rows,prefix,start

def observe_local_header(f,row,prefix,cd_start,size,d):
    tick(d);p=row["offset"];need(prefix<=p and p+30<=cd_start,"archive-local-offset")
    data=at(f,p,30,size)
    ss,ver,flags,method,tm,dt,crc,cs,us,nn,ne=struct.unpack("<4s5H3L2H",data)
    need(ss==b"PK\x03\x04" and nn==len(row["name"]) and ne<=MAX_EXTRA,"archive-local-header")
    begin=p+30+nn+ne;end=begin+row["compressed"]
    need(p<begin<=end<=cd_start,"archive-local-span")
    nm=at(f,p+30,nn,size);extra=at(f,p+30+nn,ne,size)
    need(nm==row["name"],"archive-local-name");extras(extra)
    # No attempt to decode or skip descriptor: this is numeric metadata
    # observation only, not full span/CRC/precharge validation.
    size_ok=((crc in (0,row["crc"]) and cs in (0,row["compressed"]) and us in (0,row["declared"])) if flags&8 else
             ((crc,cs,us)==(row["crc"],row["compressed"],row["declared"])))
    return flags,method,size_ok,(p,end)
def observe_headers(f,size,d,guard,provisional):
    def on_first(i,row,prefix,cd,scope):
        c,m=row["flags"],row["method"];u,b,h=old_reasons(c,m)
        v={"ordinal0":i,"scope":scope,"category":category(row),"centralFlags":c,"centralMethod":m,
           "oldUnsupportedMask":u,"oldMethodUnsupported":b,"oldNonDeflateSpeedHintPredicate":h,
           "storedSpeedHint":m==0 and bool(c&6),"localFlags":None,"localMethod":None,"localSizesCondition":None}
        # No local read before complete central structural/path validation.
        provisional.append(v)
    rows,prefix,cd=observe_central(f,size,d,guard,on_first)
    keys=[i for i,r in enumerate(rows) if r["path"]==KEY and not r["isDir"]]
    need(len(keys)==1,"archive-install-key");stop=keys[0]
    counts=collections.Counter();first=None;spans=[];old_failed=stock_local_failed=mismatch=prefix_old=suffix_old=prefix_stock=suffix_stock=0
    for i,row in enumerate(rows):
        tick(d);flags,method,sz,span=observe_local_header(f,row,prefix,cd,size,d);spans.append(span)
        cf,cm=row["flags"],row["method"];unknown,method_bad,hints=old_reasons(cf,cm)
        loc_bad=flags&~ALLOWED;loc_method=method not in (0,8)
        scope="install-prefix" if i<=stop else "ignored-suffix";c=category(row)
        v=(scope,c,cf,cm,flags,method,unknown,method_bad,hints,loc_bad,loc_method,flags==cf,method==cm,sz)
        counts[v]+=1;need(len(counts)<=MAX_GROUPS,"archive-diagnostic-group-cap")
        if unknown or method_bad or hints:
            old_failed+=1
            if i<=stop:prefix_old+=1
            else:suffix_old+=1
            if first is None:first={"ordinal0":i,"scope":scope,"category":c,"centralFlags":cf,"centralMethod":cm,
                "localFlags":flags,"localMethod":method,"oldUnsupportedMask":unknown,"oldMethodUnsupported":method_bad,
                "oldNonDeflateSpeedHintPredicate":hints,"storedSpeedHint":cm==0 and bool(cf&6),
                "stockLocalUnsupportedMask":loc_bad,"stockLocalMethodUnsupported":loc_method,
                "sameCentralLocalFlags":flags==cf,"sameCentralLocalMethod":method==cm,"localSizesCondition":sz}
        if loc_bad or loc_method:
            stock_local_failed+=1
            if i<=stop:prefix_stock+=1
            else:suffix_stock+=1
        if flags!=cf or method!=cm:mismatch+=1
        if i%128==0:guard()
    ordered=sorted(spans)
    need(all(a<b and (i==0 or ordered[i-1][1]<=a) for i,(a,b) in enumerate(ordered)),"archive-overlap")
    hist=[]
    for k,n in sorted(counts.items()):
        scope,c,cf,cm,lf,lm,ub,mb,h,lb,lmb,fe,me,sz=k
        hist.append({"scope":scope,"category":c,"centralFlags":cf,"centralMethod":cm,"localFlags":lf,"localMethod":lm,
                     "oldUnsupportedMask":ub,"oldMethodUnsupported":mb,"oldNonDeflateSpeedHintPredicate":h,
                     "storedSpeedHint":cm==0 and bool(cf&6),
                     "stockLocalUnsupportedMask":lb,"stockLocalMethodUnsupported":lmb,"sameCentralLocalFlags":fe,
                     "sameCentralLocalMethod":me,"localSizesCondition":sz,"count":n})
    guard();tick(d)
    return {"status":"GO-metadata-header-observation-only","actualCentralRows":len(rows),
            "actualInstallKeyOrdinal0":stop,"actualSelectedPrefixRows":stop+1,"actualIgnoredSuffixRows":len(rows)-stop-1,
            "actualOldCentralFlagFailureCount":old_failed,"actualOldSelectedPrefixFlagFailureCount":prefix_old,
            "actualOldIgnoredSuffixFlagFailureCount":suffix_old,"actualFirstOldCentralFlagFailure":first,
            "actualStockLocalFlagOrMethodFailureCount":stock_local_failed,"actualStockSelectedPrefixLocalFailureCount":prefix_stock,
            "actualStockIgnoredSuffixLocalFailureCount":suffix_stock,"actualCentralLocalFlagsOrMethodMismatchCount":mismatch,
            "actualNumericHeaderGroups":hist,"actualDeclaredHeaderPlusMemberDataExtentsNonoverlap":True,
            "actualTargetedMemberPayloadOrDescriptorParse":False,"actualMemberInflatePerformed":False,
            "actualFullBinarySHAWireRead":True,"actualEOCDTailMayContainMemberWireBytes":True,"actualCRCOrInflatedSizeVerified":False,
            "actualOldInstallPrechargeAdmission":False,"actualBazelActorStarts":0}
def inspect_official_metadata(path,d,guard):
    path=Path(path);need(path.is_absolute() and path.resolve(strict=True)==path,"official-binary-rejoin")
    a=path.lstat();need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size==OFFICIAL_BAZEL[0],"official-binary-size")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC);h=hashlib.sha256();n=0
    with os.fdopen(fd,"rb") as f:
        need(ident(a)==ident(os.fstat(f.fileno())),"official-binary-rejoin")
        while True:
            tick(d);b=f.read(CHUNK)
            if not b:break
            n+=len(b);need(n<=OFFICIAL_BAZEL[0],"official-binary-size");h.update(b);guard()
        need([n,h.hexdigest()]==OFFICIAL_BAZEL,"official-binary-hash")
        tick(d);guard();provisional=[]
        try:result=observe_headers(f,n,d,guard,provisional)
        except Hold as e:
            # Fixed partial numeric observation only. The old structural
            # rejection is not waived, and no complete histogram is claimed.
            code=e.args[0] if len(e.args)==1 and type(e.args[0]) is str and e.args[0] in METADATA_H_CODES else "archive-diagnostic-unclassified"
            result={"status":"H-metadata-structure","actualFixedStructuralCode":code,
                    "actualFirstOldCentralFlagFailureProvisional":provisional[0] if provisional else None,
                    "actualCompleteHeaderHistogram":False,"actualTargetedMemberPayloadOrDescriptorParse":False,
                    "actualMemberInflatePerformed":False,"actualFullBinarySHAWireRead":True,
                    "actualEOCDTailMayContainMemberWireBytes":True,
                    "actualOldInstallPrechargeAdmission":False,"actualBazelActorStarts":0}
        need(ident(a)==ident(os.fstat(f.fileno()))==ident(path.lstat()),"official-binary-rejoin")
    guard();tick(d);result["actualOfficialBazelPin"]=OFFICIAL_BAZEL;return result
