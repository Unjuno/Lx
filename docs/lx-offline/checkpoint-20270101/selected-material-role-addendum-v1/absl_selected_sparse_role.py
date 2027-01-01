#!/usr/bin/env python3
"""Exact stock XLA df971 Abseil source overlay for the selected direct aquery.

This is not an acquisition, patch subprocess, new repository rule, configured
action or build. The same-job caller must bind both already verified held raw
roles, exact helper module bytes and the existing aggregate guard. Preserve the
stock source and all untouched leaves via canonical direct source aliases.
"""
import hashlib,json,os,re,stat,time
from pathlib import Path
LOCK=json.loads(r'''{"rawCommit":"fb3621f4f897824c0dbe0615fa94543df6192f30","rawArchiveSHA":"0320586856674d16b0b7a4d4afb22151bdc798490bb7f295eddd8f6a62b46fea","xlaCommit":"df971129bd82e381954da0185b534220e21798a4","xlaArchiveSHA":"11e9a568320cf7e7d61819620fd369927527ecefb68d5d1154b1521456bbdb72","xlaMembers":{"third_party/absl/workspace.bzl":[1581,"8a2513960e98ff5909e81da3399aefbaf58632f97514444a80c116904eab81cc"],"third_party/absl/com_google_absl.BUILD":[114,"fffe3f30e1474464e51b0bc775e3ec6881eb14c0cf9a4153e0e6cd1fa2775dda"],"third_party/absl/nvidia_jetson.patch":[1514,"bf78f03bcf36d38f9e8e4bdbb317b790f56208ab90b9fbe133afe2cd03cc59d0"],"third_party/absl/build_dll.patch":[1237,"ec37940b46940344965dc4af302a33f6838a2f174f9d669cc93816ff14036bc4"],"third_party/repo.bzl":[5952,"0f07c92cb9ff721450367a8a903caafa832ea29beaa539bf1de0858080ff9dad"]},"rawFiles":{"absl/base/config.h":[36223,"2a26db4f165ae861e5cdd47c602eecd922ae22fa54d131e3f4ccbfb6924cd87a"],"absl/BUILD.bazel":[3172,"c136f40986f76c934221de065f1a16dd1117457cef449c143890c8a373440631"],"absl/copts/configure_copts.bzl":[2529,"74c4b09ffe95c8650fcb008a702e38391c896ac6dc62731db24ec8513cf58630"],"BUILD.bazel":[781,"185e9078455dff6d28c258bc22eabe0d20b511e89307ffcb1b6fc92a7e986b7c"]},"patches":[{"patch":"third_party/absl/nvidia_jetson.patch","path":"absl/base/config.h","oldPin":[36223,"2a26db4f165ae861e5cdd47c602eecd922ae22fa54d131e3f4ccbfb6924cd87a"],"newPin":[36243,"3aab9a9d3d7757af9f8b16c4826c6a876bc86985f67bd5e13500d1f924e9cabf"],"declaredOldLine":926,"actualLine":899,"sectionPin":[580,"c557b43e72e054120cad814db00f89e731d0322b7363de23f0b0fb3bab9fdc4d"],"oldLines":7,"newLines":7,"actualEmptyContextLines":0},{"patch":"third_party/absl/build_dll.patch","path":"absl/BUILD.bazel","oldPin":[3172,"c136f40986f76c934221de065f1a16dd1117457cef449c143890c8a373440631"],"newPin":[3492,"827d711abbb96ea7de78eed80a7d23b6bf203318dd42904ed74b14a916dc04ff"],"declaredOldLine":15,"actualLine":15,"sectionPin":[726,"7ea86b89639a0a263e804bc53cf0121e492254c493b6afa2aa312a4b51a9367f"],"oldLines":11,"newLines":26,"actualEmptyContextLines":4},{"patch":"third_party/absl/build_dll.patch","path":"absl/copts/configure_copts.bzl","oldPin":[2529,"74c4b09ffe95c8650fcb008a702e38391c896ac6dc62731db24ec8513cf58630"],"newPin":[2626,"173050de26b7e322c81412dfd259ac1cdc032e41f56234e62d0e6f36da7d11b5"],"declaredOldLine":27,"actualLine":27,"sectionPin":[511,"3cc1ed262ee5976a9c631c30d2e1103c971a4d49ddd7f25bda69a50cc828c229"],"oldLines":6,"newLines":9,"actualEmptyContextLines":1}],"patchUtil":{"commit":"9ba2ab4062387b9b6b8240520c188c99cc102cb0","path":"src/main/java/com/google/devtools/build/lib/bazel/repository/PatchUtil.java","pin":[23324,"e396c2622c5be2604a88a3e024337d96c7b73957bd55862c1ec80d4ce0f51138"],"git":"08912bb7db89fbec2d63d5c313bf8f6ae495cb56"},"parserPin":[19521,"8853bbb3a54dbf013cdac77429d6312cdf52ed819c15cb378941600f7a92c6c6"],"ioPin":[21313,"5035aaf2ec814071107b0d6d11118175f970b54baf7e6a7689ee41bcd4674b38"]}''')
RAW="com_google_absl";XLA="xla";FINAL="absl-selected"
WRAPPER="third_party/absl/com_google_absl.BUILD";ROOT_BUILD="BUILD.bazel"
ORDER=("third_party/absl/nvidia_jetson.patch","third_party/absl/build_dll.patch")
PATCHED=tuple(q["path"] for q in LOCK["patches"])
TOUCHED=frozenset((*PATCHED,ROOT_BUILD))
DIRS=("","absl","absl/base","absl/copts")
ALLOW=(FINAL,RAW,XLA)
M=1<<20;RESERVE=128*M;STAGE_CAP=16*M;ROWS_CAP=20000;JSON_CAP=16*M
class Hold(Exception):pass
def need(v,c):
    if not v:raise Hold(c)
def tick(d):need(type(d)is int and time.monotonic_ns()<=d,"absl-deadline")
def pin(b):return [len(b),hashlib.sha256(b).hexdigest()]
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def st9(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def shape(x):return type(x)is list and len(x)==9 and all(type(k)is int and k>=0 for k in x)
def rel(p,root=False):
    if root and p=="":return ()
    need(type(p)is str and len(p.encode("utf8"))<=4095 and not p.startswith("/") and
         all(x not in ("",".","..") and not any(c in x for c in "\0\r\n\\") for x in p.split("/")) and
         len(p.split("/"))<=64,"absl-path")
    return tuple(p.split("/"))
def roots(job,run):
    need(type(job)is str and job.startswith("/") and not any(x in ("",".","..") for x in job[1:].split("/")) and
         type(run)is str and re.fullmatch(r"[0-9]{1,20}",run) and Path(job).name=="lx-bazel741-host-"+run,"absl-job")
    j=Path(job);return j,j/"material"/RAW,j/"material"/XLA,j/"material/target-derived"/FINAL
def fixed_sections(p,b,parser):
    # Only authenticated exact stock bytes; never normalize the held file.
    need(p in ORDER and type(b)is bytes and pin(b)==LOCK["xlaMembers"][p] and b.endswith(b"\n"),"absl-patch-pin")
    rows=[x for x in LOCK["patches"] if x["patch"]==p]
    ls=b.splitlines(keepends=True);starts=[i for i,l in enumerate(ls) if l.startswith(b"diff --git a/")]
    need(len(starts)==len(rows) and (starts[0]>0 if p==ORDER[0] else starts[0]==0),"absl-patch-roster")
    out=[]
    for k,e in enumerate(rows):
        sec=ls[starts[k]:starts[k+1] if k+1<len(starts) else len(ls)]
        path=e["path"].encode("ascii")
        need(pin(b"".join(sec))==e["sectionPin"] and sec[0]==b"diff --git a/"+path+b" b/"+path+b"\n","absl-patch-section-pin")
        old=b"--- a/"+path;new=b"+++ b/"+path
        i=1;norm=[sec[0]]
        if p==ORDER[0]:
            need(re.fullmatch(rb"index [0-9a-f]{11}\.\.[0-9a-f]{11} 100644\n",sec[i]) and
                 sec[i+1]==old+b"\n" and sec[i+2]==new+b"\n","absl-patch-frame")
            norm.append(sec[i]);i+=1
        else:
            need(sec[i]==old+b"\t(revision "+LOCK["rawCommit"].encode("ascii")+b")\n" and
                 re.fullmatch(re.escape(new)+rb"\t\(date [0-9]{13}\)\n",sec[i+1]),"absl-patch-frame")
        norm.extend([old+b"\n",new+b"\n"]);i+=2
        h=re.fullmatch(rb"@@ -([0-9]+),([0-9]+) \+([0-9]+),([0-9]+) @@.*\n",sec[i])
        need(h is not None and int(h[1])==int(h[3])==e["declaredOldLine"] and
             int(h[2])==e["oldLines"] and int(h[4])==e["newLines"],"absl-patch-frame")
        norm.append(sec[i]);i+=1;before=after=blank=0
        while before<e["oldLines"] or after<e["newLines"]:
            need(i<len(sec),"absl-patch-frame");l=sec[i];i+=1
            # Bazel 7.4.1 PatchUtil.getLineType accepts empty context during a
            # counted chunk only. This exact parser view adds the context
            # marker; original stock bytes and section pins stay unchanged.
            if l==b"\n":l=b" \n";blank+=1
            need(l[:1] in (b" ",b"-",b"+") and l.endswith(b"\n"),"absl-patch-frame")
            before+=int(l[:1] in (b" ",b"-"));after+=int(l[:1] in (b" ",b"+"))
            need(before<=e["oldLines"] and after<=e["newLines"],"absl-patch-frame")
            norm.append(l)
        need(i==len(sec) and blank==e["actualEmptyContextLines"],"absl-patch-frame")
        q=parser["parse_patch"](b"".join(norm))
        need(type(q)is list and len(q)==1 and q[0]["path"]==e["path"] and len(q[0]["hunks"])==1,"absl-patch-frame")
        out.append((e,q[0]["hunks"]))
    return out
def patch_bytes(patches,raw_files,parser):
    need(type(patches)is dict and set(patches)==set(ORDER) and
         type(raw_files)is dict and set(raw_files)==set(PATCHED),"absl-patch-roster")
    final={};proof=[]
    for p in ORDER:
        for e,hunks in fixed_sections(p,patches[p],parser):
            k=e["path"];old=raw_files[k]
            need(type(old)is bytes and pin(old)==e["oldPin"],"absl-patch-old")
            new,fw=parser["exact_hunks"](old,hunks);old2,rv=parser["exact_hunks"](new,hunks,True)
            need(old2==old and pin(new)==e["newPin"] and len(fw)==len(rv)==1 and
                 fw[0]["actualLine"]==rv[0]["actualLine"]==e["actualLine"],"absl-patch-new")
            final[k]=new;proof.append({**e,"actualForward":fw,"actualReverse":rv,"actualReverseExact":True})
    need(set(final)==set(PATCHED),"absl-patch-roster")
    return final,proof
def held_role(reader,role,base,sha,d):
    tick(d);r=reader.row;p=r["actualSameRunOfficialArchivePin"];s=r["actualRoleRootStat9"]
    cap=64*M if role==RAW else 512*M
    need(reader.role==role and reader.root==base and reader.rootst==s and reader.db is not None and
         r["actualRoleLedgerKind"]=="raw" and r.get("actualCompleteCurrentRoleVerified") is True and
         r["actualRoleRoot"]==str(base) and shape(s) and stat.S_ISDIR(s[2]) and not s[2]&0o222 and
         type(p)is list and len(p)==2 and type(p[0])is int and 0<p[0]<=cap and p[1]==sha and
         base.resolve(strict=True)==base and st9(base.lstat())==s,"absl-current-raw-role")
    reader.db.check(d)
    return {"actualRole":role,"actualRoot":str(base),"actualRootStat9":s,
            "actualRawArchivePin":p,"actualLedgerPin":r["actualLedgerPin"],
            "actualPriorReceiptPin":r["actualRolePriorReceiptPin"]}
def file_row(reader,p,want):
    q=reader.entry(p);need(type(q)is dict and q["path"]==p and q["kind"]=="file" and q["pin"]==want,
                           "absl-raw-file")
    s=q["physicalIdentity"]["stat9"]
    need(shape(s) and stat.S_ISREG(s[2]) and not s[2]&0o222 and s[3]==1 and s[6]==want[0],
         "absl-raw-file")
    return q
def bound_endpoint(reader,p,e):
    need(type(e)is dict and set(e)=={"physicalRole","physicalRelative","physicalKind","actualResolvedStat9"} and
         e["physicalRole"]==reader.role and e["physicalKind"] in ("dir","file","hard") and
         shape(e["actualResolvedStat9"]),"absl-endpoint")
    q=reader.entry(p);need(q is not None,"absl-endpoint");z=q["physicalIdentity"]
    if q["kind"]=="sym":
        need(z["actualResolvedRelative"]==e["physicalRelative"] and z["actualResolvedStat9"]==e["actualResolvedStat9"],"absl-endpoint")
    else:need(p==e["physicalRelative"] and z["stat9"]==e["actualResolvedStat9"] and q["kind"]==e["physicalKind"],"absl-endpoint")
    target=reader.root.joinpath(*rel(e["physicalRelative"],True))
    need(target.resolve(strict=True)==target and st9(target.lstat())==e["actualResolvedStat9"] and
         reader.endpoint_rejoin(e) is True,"absl-endpoint")
    return target
def crosses(p):
    a=rel(p,True);return any(a[:len(rel(t))]==rel(t) or rel(t)[:len(a)]==a for t in TOUCHED)
def sibling_alias(raw,p):
    e=raw.endpoint(p);q=bound_endpoint(raw,p,e)
    need(not crosses(e["physicalRelative"]),"absl-crosses-patch")
    return {"path":p,"kind":"sym","rawLink":str(q),"endpoint":e}
def source_forest(raw,xla,raw_anchors,xla_anchors,final,d,guard):
    # Exact current explicit directories/children, one canonical direct
    # untouched raw alias per boundary. A raw symlink crossing a changed
    # source path would expose old source and is a hold, never rewritten.
    for p,v in raw_anchors.items():need(file_row(raw,p,LOCK["rawFiles"][p])==v,"absl-anchor")
    for p,v in xla_anchors.items():need(file_row(xla,p,LOCK["xlaMembers"][p])==v,"absl-anchor")
    links=raw.symlinks();need(type(links)is list and len(links)<=ROWS_CAP and len(set(links))==len(links),"absl-link-index")
    for p in links:
        tick(d);q=raw.entry(p);need(q is not None and q["kind"]=="sym","absl-link-index")
        e=raw.endpoint(p);bound_endpoint(raw,p,e);need(not crosses(e["physicalRelative"]),"absl-crosses-patch")
    rows=[]
    for parent in DIRS:
        tick(d);z=raw.entry(parent)
        need(z is not None and z["kind"]=="dir" and stat.S_ISDIR(z["physicalIdentity"]["stat9"][2]),"absl-dir")
        found=raw.children(parent);need(type(found)is list and len(set(found))==len(found) and len(found)<=ROWS_CAP,"absl-dir")
        children={p[len(rel(parent,True))] for p in map(rel,TOUCHED|set(DIRS[1:])) if
                  len(p)==len(rel(parent,True))+1 and p[:-1]==rel(parent,True)}
        need(children<=set(found),"absl-directory-roster")
        for name in sorted(found):
            need(len(rel(name))==1,"absl-child");p=(parent+"/" if parent else "")+name
            need(raw.entry(p) is not None,"absl-child")
            if p in DIRS:row={"path":p,"kind":"dir"}
            elif p in PATCHED:
                s=raw_anchors[p]["physicalIdentity"]["stat9"]
                row={"path":p,"kind":"file","pin":pin(final[p]),"mode":0o500 if s[2]&0o111 else 0o400}
            elif p==ROOT_BUILD:
                e=xla.endpoint(WRAPPER);q=bound_endpoint(xla,WRAPPER,e)
                need(e["physicalRelative"]==WRAPPER and e["physicalKind"]=="file" and
                     e["actualResolvedStat9"]==xla_anchors[WRAPPER]["physicalIdentity"]["stat9"],"absl-wrapper")
                row={"path":p,"kind":"sym","rawLink":str(q),"endpoint":e}
            else:row=sibling_alias(raw,p)
            rows.append(row);need(len(rows)+1<=ROWS_CAP,"absl-row-cap")
            guard();tick(d)
    paths={r["path"]:r for r in rows};need(len(paths)==len(rows) and set(p for p,r in paths.items() if r["kind"]=="file")==set(PATCHED) and
         set(p for p,r in paths.items() if r["kind"]=="dir")==set(DIRS[1:]) and ROOT_BUILD in paths and
         sum(r.get("endpoint",{}).get("physicalRole")==XLA for r in rows)==1,"absl-roster")
    need(len(canon(rows))<=JSON_CAP,"absl-row-cap")
    return sorted(rows,key=lambda x:x["path"])
def prepare(job,run,raw,xla,parser,helper_pins,guard,d):
    # Exact pinned loader actual in caller, no arbitrary callback selection.
    need(helper_pins=={"parser":LOCK["parserPin"],"io":LOCK["ioPin"]},"absl-helper-pins")
    j,rr,xr,out=roots(job,run);guard()
    roles=[held_role(raw,RAW,rr,LOCK["rawArchiveSHA"],d),held_role(xla,XLA,xr,LOCK["xlaArchiveSHA"],d)]
    need(raw.owned==xla.owned and raw.d==xla.d==d,"absl-current-raw-role")
    ra={p:file_row(raw,p,w) for p,w in LOCK["rawFiles"].items()}
    xa={p:file_row(xla,p,w) for p,w in LOCK["xlaMembers"].items()}
    old={p:raw.read(p,ra[p]) for p in PATCHED};patches={p:xla.read(p,xa[p]) for p in ORDER}
    # Read only exact stock patch and modified preimages. The stock build-file
    # wrapper stays a genuine raw XLA endpoint, not copied/generated bytes.
    final,proof=patch_bytes(patches,old,parser)
    rows=source_forest(raw,xla,ra,xa,final,d,guard)
    plan={"schema":"lx-absl-selected-stock-source-role-v1","job":str(j),"run":run,"output":str(out),
          "rawRoles":roles,"rawAnchors":ra,"xlaAnchors":xa,"patchProof":proof,"rows":rows,
          "allowedEndpointRoles":list(ALLOW),"actualRequiredWriterReserveInsideAggregate":RESERVE,"actualFullTargetAdmission":False}
    need(len(canon(plan))<=JSON_CAP,"absl-plan-cap")
    return plan,final
def check_source(plan,raw,xla,final,d,guard,rederive=False):
    j,rr,xr,out=roots(plan["job"],plan["run"])
    need(plan["schema"]=="lx-absl-selected-stock-source-role-v1" and plan["output"]==str(out) and plan["allowedEndpointRoles"]==list(ALLOW) and
         plan["actualRequiredWriterReserveInsideAggregate"]==RESERVE and plan["actualFullTargetAdmission"] is False and
         plan["rawRoles"]==[held_role(raw,RAW,rr,LOCK["rawArchiveSHA"],d),held_role(xla,XLA,xr,LOCK["xlaArchiveSHA"],d)],
         "absl-source-rejoin")
    need(set(final)==set(PATCHED) and all(pin(final[e["path"]])==e["newPin"] for e in LOCK["patches"]),"absl-source-rejoin")
    if rederive:
        need(source_forest(raw,xla,plan["rawAnchors"],plan["xlaAnchors"],final,d,guard)==plan["rows"],"absl-plan-rejoin")
    return out
def endpoint_current(row,raw,xla):
    e=row["endpoint"];reader=xla if e["physicalRole"]==XLA else raw
    need(e["physicalRole"] in (RAW,XLA) and (e["physicalRole"]!=XLA or
         row["path"]==ROOT_BUILD and e["physicalRelative"]==WRAPPER and e["physicalKind"]=="file"),"absl-endpoint")
    p=reader.root.joinpath(*rel(e["physicalRelative"],True))
    need(str(p)==row["rawLink"] and p.resolve(strict=True)==p and st9(p.lstat())==e["actualResolvedStat9"] and
         reader.endpoint_rejoin(e) is True,"absl-endpoint")
    return p
def inspect_current(plan,raw,xla,final,io,guard,d,prior=None):
    out=check_source(plan,raw,xla,final,d,guard)
    rows=[];aliases=[];charged=logical=0
    wanted={"":{"path":"","kind":"dir"},**{r["path"]:r for r in plan["rows"]}}
    dirs={p:set() for p in DIRS}
    for p in wanted:
        if p:parent,_,n=p.rpartition("/");need(parent in dirs,"absl-roster");dirs[parent].add(n or p)
    for p,r in sorted(wanted.items()):
        tick(d);q=out.joinpath(*rel(p,True));need(not p or q.parent.resolve(strict=True)==q.parent,"absl-path-rejoin")
        a=q.lstat();k=r["kind"];s=st9(a);fp=rawlink=target=None
        identity={"stat9":s,"actualResolvedRelative":None,"actualResolvedStat9":None}
        if k=="dir":
            need(stat.S_ISDIR(a.st_mode) and stat.S_IMODE(a.st_mode)==0o500 and q.resolve(strict=True)==q,"absl-dir-rejoin")
            names=set()
            with os.scandir(q) as it:
                for z in it:
                    tick(d);names.add(z.name);need(len(names)<=ROWS_CAP,"absl-row-cap")
            need(names==dirs[p],"absl-dir-rejoin")
        elif k=="file":
            need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and stat.S_IMODE(a.st_mode)==r["mode"] and
                 q.resolve(strict=True)==q and a.st_size==r["pin"][0],"absl-file-rejoin")
            fp=r["pin"]
            if prior is None:
                got,s2=io["stream_pin"](q,4*M,d,guard);need(got==fp and s2==s,"absl-file-rejoin")
            logical+=a.st_size
        else:
            ep=endpoint_current(r,raw,xla);e=r["endpoint"];target=e["physicalRelative"];rawlink=r["rawLink"]
            need(stat.S_ISLNK(a.st_mode) and os.readlink(q)==rawlink and q.resolve(strict=True)==ep and
                 a.st_size==len(rawlink.encode("utf8")),"absl-alias-rejoin")
            identity.update(actualResolvedRelative=target,actualResolvedStat9=e["actualResolvedStat9"])
            aliases.append({"logicalRole":FINAL,"logicalRelative":p,"physicalRole":e["physicalRole"],"physicalRelative":target,
                            "aliasKind":"directory-prefix" if e["physicalKind"]=="dir" else "regular-leaf","rawLink":rawlink,
                            "actualAliasStat9":s,"actualResolvedStat9":e["actualResolvedStat9"]})
            logical+=a.st_size
        need(st9(q.lstat())==s,"absl-path-rejoin")
        rows.append({"path":p,"kind":k,"explicit":True,"pin":fp,"rawLink":rawlink,"relativeTarget":target,"physicalIdentity":identity})
        charged+=max(a.st_blocks*512,a.st_size if k!="dir" else 0)
        need(len(rows)<=ROWS_CAP and charged<=STAGE_CAP,"absl-stage-cap");guard();tick(d)
    need(sum(x["physicalRole"]==XLA for x in aliases)==1,"absl-wrapper")
    if prior is not None:need(rows==prior["rows"] and aliases==prior["aliases"] and charged==prior["charged"],"absl-current-rejoin")
    return {"rows":rows,"aliases":aliases,"charged":charged,"logical":logical}
def materialize(plan,final,expected_plan_pin,raw,xla,io,guard,d,selected,reserved_bytes):
    need(selected is True and reserved_bytes==RESERVE and pin(canon(plan))==expected_plan_pin,"absl-scope")
    guard();out=check_source(plan,raw,xla,final,d,guard,True)
    need(out.parent.resolve(strict=True)==out.parent and not os.path.lexists(out),"absl-new-root")
    out.mkdir(mode=0o700)
    for r in sorted(plan["rows"],key=lambda r:(len(rel(r["path"])),r["path"])):
        tick(d);p=out.joinpath(*rel(r["path"]));need(p.parent.resolve(strict=True)==p.parent and not os.path.lexists(p),"absl-new-path")
        if r["kind"]=="dir":p.mkdir(mode=0o700)
        elif r["kind"]=="file":
            b=final[r["path"]];need(pin(b)==r["pin"],"absl-file-rejoin");io["write_new"](p,b,r["mode"],d,guard)
        else:os.symlink(str(endpoint_current(r,raw,xla)),p)
        guard();tick(d)
    for p in sorted(DIRS,key=lambda p:(-len(rel(p,True)),p)):
        q=out.joinpath(*rel(p,True));s=q.lstat();fd=os.open(q,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            need(st9(s)==st9(os.fstat(fd)) and q.resolve(strict=True)==q,"absl-dir-seal")
            os.fchmod(fd,0o500);need(st9(os.fstat(fd))==st9(q.lstat()),"absl-dir-seal");os.fsync(fd)
        finally:os.close(fd)
        guard();tick(d)
    actual=inspect_current(plan,raw,xla,final,io,guard,d)
    def jsonl_pin(rows):
        h=hashlib.sha256();n=0
        for r in rows:
            b=canon(r)+b"\n";n+=len(b);need(n<=JSON_CAP,"absl-jsonl-cap");h.update(b)
        return [n,h.hexdigest()]
    authority={"actualRoot":str(out),"actualRootStat9":actual["rows"][0]["physicalIdentity"]["stat9"],
               "actualCompleteRows":len(actual["rows"]),"actualCompleteAliases":len(actual["aliases"]),
               "actualCompleteRowsJSONLPin":jsonl_pin(actual["rows"]),"actualCompleteAliasesJSONLPin":jsonl_pin(actual["aliases"]),
               "actualExactSourcePlanPin":expected_plan_pin}
    ap=pin(canon(authority))
    def current(deadline):
        need(deadline==d and pin(canon(plan))==expected_plan_pin,"absl-current-rejoin")
        inspect_current(plan,raw,xla,final,io,guard,d,actual)
        return {"actualCompleteCurrentRoleVerified":True,"actualRoleRowsAuthorityPin":ap}
    # The selected integrated caller must invoke the already pinned generic
    # writer with these actual rows/current callback while both readers are
    # held, then call finish() once on each, bind both exact finished receipts,
    # and only then admit the derived role. A callback alone never suffices.
    return {"actual":actual,"authority":authority,"current":current,
            "actualAllowedAliasEndpointRoles":list(ALLOW),"actualFullTargetAdmission":False}
