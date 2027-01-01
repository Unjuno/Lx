"""Inactive same-run StableHLO raw-to-selected role adapter.
No fetch, command, Bazel, build or materialization on import. Exact two patch
members are supplied by the separately authenticated XLA raw/derived role
bridge. Source-only; actual material/role writer/target admission separate.
The current stock raw archive remains immutable.
"""
import hashlib,json,os,re,stat,time
from pathlib import Path,PurePosixPath
M=1<<20
ROLE="stablehlo-selected"; RAW="stablehlo"
RAW_ARCHIVE_SHA="cba3932c3629f234669ae217cead380e34f7f06721a3ac0195f14c0f59cee962"
STOCK_MEMBER=("xla","third_party/stablehlo/temporary.patch")
NESTED_MEMBER=("xla-selected","third_party/stablehlo/lx_static_wasip1_reference.patch")
DONOR_PARSER_PIN=[19521,"8853bbb3a54dbf013cdac77429d6312cdf52ed819c15cb378941600f7a92c6c6"]
DONOR_IO_PIN=[21313,"5035aaf2ec814071107b0d6d11118175f970b54baf7e6a7689ee41bcd4674b38"]
LOCKS=json.loads(r'''{"stock":[266390,"bdde9343011171718e6d630dcf8ce646325dc0512a1b36a9aa0e9bc897435301"],"nested":[23904,"b2dba4f2dec0130d5e9d0d087fea71f9bcf2cfc5798ed64d92d89195176a0a42"],"buildRaw":[52221,"bf569d48728ff9c1faf6f54cc545734c1049804e9da4c9762c565eb1dea3ee0e"],"buildFinal":[53827,"8a67ee6366a787f35b6dd39f011eae625e868f190f5d0cebcbb3e1fa587c33e6"],"td":[["stablehlo/dialect/Base.td",[20248,"15c2d9d02a76cb3f9aea024cdae60a687f022a49c67d02218ef73544bd396a35"],[20248,"15c2d9d02a76cb3f9aea024cdae60a687f022a49c67d02218ef73544bd396a35"]],["stablehlo/dialect/ChloEnums.td",[3796,"618b913ffcd3a9b443c54f3c4e816c33af2a45d43c9daad0690273d7749624c6"],[3796,"618b913ffcd3a9b443c54f3c4e816c33af2a45d43c9daad0690273d7749624c6"]],["stablehlo/dialect/ChloOps.td",[29865,"8c72feb2186dfaec80ef4a5857a570b465b6a247d1a9d9578ace297c60506475"],[29865,"8c72feb2186dfaec80ef4a5857a570b465b6a247d1a9d9578ace297c60506475"]],["stablehlo/dialect/StablehloAttrs.td",[8871,"bdaab5a59116646291514cc45ede115c0b457b4f5cef4de4a2fc1758fb52bb7c"],[8871,"bdaab5a59116646291514cc45ede115c0b457b4f5cef4de4a2fc1758fb52bb7c"]],["stablehlo/dialect/StablehloEnums.td",[9037,"70d1859a1810d243e11078a02942918f39e431a1a49c6df8a2a2997b88d0ec65"],[9037,"70d1859a1810d243e11078a02942918f39e431a1a49c6df8a2a2997b88d0ec65"]],["stablehlo/dialect/StablehloOps.td",[128265,"323b4c24605e4c3cfbecff7251c9e4ef9e3ae3ea8926ab4e0401129949d12ad3"],[132853,"07f3dda7314df33a4b5ba07e56385ee239a79be51f21bfc7b0f28aeaad48b683"]],["stablehlo/dialect/StablehloTypes.td",[1149,"d3d042ff25fcbede4a0cbf82cc6f2954da3055b3fa5597cedeb16d6b5b7e80bc"],[1149,"d3d042ff25fcbede4a0cbf82cc6f2954da3055b3fa5597cedeb16d6b5b7e80bc"]],["stablehlo/dialect/VhloAttrs.td",[8121,"d50da80649b16ceab38d31926f545cec1f47e4ffacd30dba7248245d2933fd9e"],[8121,"d50da80649b16ceab38d31926f545cec1f47e4ffacd30dba7248245d2933fd9e"]],["stablehlo/dialect/VhloBase.td",[1914,"bb37a86fe4a0dd31cf3da3d1a67f341199f6ef4b8644e33063a0395653a2e7ac"],[1914,"bb37a86fe4a0dd31cf3da3d1a67f341199f6ef4b8644e33063a0395653a2e7ac"]],["stablehlo/dialect/VhloDialect.td",[2599,"bb0273dec9bb08ed19152f5ba39910484276be688579c5feb5a69aee7f94dc3c"],[2787,"4d012acb98586045b0b70e02783ce82a80abbfc7eabf6fdb1112158bb07cdd9d"]],["stablehlo/dialect/VhloEnums.td",[9423,"b9e5be0891fc3ed6f2dfd78bdaf1990f89bedd2b6bab85b5daab11e2c66680f2"],[9423,"b9e5be0891fc3ed6f2dfd78bdaf1990f89bedd2b6bab85b5daab11e2c66680f2"]],["stablehlo/dialect/VhloOps.td",[39476,"5e036bde4d0897a9427778b70c9fa25bf0655f32a06661a0c97bfa20ed40d2a7"],[41647,"038b59c1e739926ddc0732024ce94d9ff9be4639170ce25a7d04b25f5639df8b"]],["stablehlo/dialect/VhloTypes.td",[14096,"354305172098b3effe521c56652f9bc40f084139dc6e28afd103a971c4a3f054"],[14096,"354305172098b3effe521c56652f9bc40f084139dc6e28afd103a971c4a3f054"]],["stablehlo/transforms/ChloDecompositionPatternsMath.td",[34156,"b8175931cf8f7d04bfc4e928682763240ed67f549e4a324266eb06ba975be36b"],[34924,"447b22e2dd5b51e6d3f3035bc3b0fa3ec3e03a43aa039400087870f500a45e4f"]]]}''')
NESTED_PATHS=frozenset(("BUILD.bazel","stablehlo/reference/Configuration.h","stablehlo/reference/Configuration.cpp",
    "stablehlo/reference/SingleDeviceApi.cpp","stablehlo/reference/SingleDeviceWire.h"))
FILE_CAP=4*M; COPY_CAP=16*M; ALIAS_CAP=16*M; PLAN_CAP=8*M; ROW_CAP=16*M
ENTRY_CAP=20000; DIR_CAP=2048; RESERVE=128*M; PATCH_SECTION_CAP=128*1024
class Hold(Exception):pass
def need(x,c):
    if not x:raise Hold(c)
def tick(d):need(type(d) is int and time.monotonic_ns()<=d,"stablehlo-role-deadline")
def pin(b):return [len(b),hashlib.sha256(b).hexdigest()]
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def st9(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def rel(s,empty=False):
    need(type(s) is str and ((s=="" and empty) or re.fullmatch(r"[A-Za-z0-9_.+@~-]+(?:/[A-Za-z0-9_.+@~-]+)*",s))
         and len(s.encode("utf8"))<=4096,"stablehlo-role-path")
    p=PurePosixPath(s)
    need((empty and s=="") or str(p)==s and all(x not in (".","..") for x in p.parts),"stablehlo-role-path")
    return () if s=="" else p.parts
def absolute(s):
    need(type(s) is str and s.startswith("/"),"stablehlo-role-root");rel(s[1:]);return Path(s)
def roots(job,run):
    j=absolute(job);need(type(run) is str and re.fullmatch(r"[0-9]{1,20}",run) and j.name=="lx-bazel741-host-"+run,"stablehlo-role-run")
    return j,j/"material/stablehlo",j/"material/target-derived/stablehlo-selected"
def named(root,p):return root.joinpath(*rel(p,True))
def stat_shape(s):return type(s) is list and len(s)==9 and all(type(x) is int and x>=0 for x in s)
def raw_receipt_shape(r):
    need(type(r) is dict and r.get("actualCompleteRawArchiveSourceTreeVerified") is True and
         r.get("actualScratchNoJournalRetained") is True and type(r.get("actualSameRunOfficialArchivePin")) is list and
         len(r["actualSameRunOfficialArchivePin"])==2 and type(r["actualSameRunOfficialArchivePin"][0]) is int and
         0<r["actualSameRunOfficialArchivePin"][0]<=128*M and r["actualSameRunOfficialArchivePin"][1]==RAW_ARCHIVE_SHA and
         stat_shape(r.get("actualRawRootStat9")) and stat.S_ISDIR(r["actualRawRootStat9"][2]),"stablehlo-role-raw-receipt")
    return r["actualRawRootStat9"]
def patch_binding(held,member,want):
    # Held current role-bridge row, not a user-selected filesystem path.
    need(type(held) is dict and held.get("role")==member[0] and held.get("relativePath")==member[1]
         and held.get("pin")==want and stat_shape(held.get("stat9")) and stat.S_ISREG(held["stat9"][2]) and
         held["stat9"][6]==want[0] and not held["stat9"][2]&0o222,"stablehlo-role-patch-authority")
    return {"role":member[0],"relativePath":member[1],"pin":want,"stat9":held["stat9"]}
def patch_sections(raw,parser):
    """Reuse the pinned donor's exact framing parser per section. This role
    adds only authenticated whole-file create/delete metadata; no fuzz, copying,
    renames, binary or no-final-newline normalization."""
    need(type(raw) is bytes and 0<len(raw)<=512*1024 and raw.endswith(b"\n") and b"\0" not in raw,
         "stablehlo-role-patch-bytes")
    lines=raw.splitlines(keepends=True);sections=[];current=[]
    prefixes=(b"diff --git a/",b"diff -ruN --strip-trailing-cr a/")
    for line in lines:
        if line.startswith(prefixes):
            if current:sections.append(current)
            current=[line]
        elif current:current.append(line)
        else:need(line in (b"\n",b"Auto generated patch. Do not edit or delete it, even if empty.\n"),
                   "stablehlo-role-patch-preamble")
    if current:sections.append(current)
    need(1<=len(sections)<=128,"stablehlo-role-patch-section-cap")
    results=[];seen=set()
    for sec in sections:
        head=sec[0];pref=prefixes[0] if head.startswith(prefixes[0]) else prefixes[1]
        parts=head[len(pref):-1].split(b" b/")
        need(len(parts)==2 and parts[0]==parts[1],"stablehlo-role-patch-path")
        path=parts[0].decode("ascii","strict");rel(path);need(path not in seen,"stablehlo-role-patch-roster");seen.add(path)
        oldmarker=b"--- a/"+parts[0]+b"\n";newmarker=b"+++ b/"+parts[0]+b"\n"
        mode=None;kind="modify";norm=[head];i=1
        # Restrict exact mode metadata to ordinary regular source files.
        if i<len(sec) and sec[i].startswith((b"new file mode ",b"deleted file mode ")):
            v=sec[i].rstrip(b"\n").split();need(len(v)==4 and v[3] in (b"100644",b"100755"),"stablehlo-role-patch-mode")
            kind="create" if v[0]==b"new" else "delete";mode=0o500 if v[3]==b"100755" else 0o400;i+=1
        if i<len(sec) and sec[i].startswith(b"index "):
            need(re.fullmatch(rb"index [0-9a-f]{4,40}\.\.[0-9a-f]{4,40}(?: 100(?:644|755))?\n",sec[i]) is not None,
                 "stablehlo-role-patch-index")
            norm.append(sec[i]);i+=1
        need(i+1<len(sec),"stablehlo-role-patch-markers")
        markers=sec[i:i+2]
        if kind=="create":need(markers==[b"--- /dev/null\n",newmarker],"stablehlo-role-patch-markers")
        elif kind=="delete":need(markers==[oldmarker,b"+++ /dev/null\n"],"stablehlo-role-patch-markers")
        else:need(markers==[oldmarker,newmarker],"stablehlo-role-patch-markers")
        norm.extend([oldmarker,newmarker]);norm.extend(sec[i+2:])
        b=b"".join(norm);need(len(b)<=PATCH_SECTION_CAP,"stablehlo-role-patch-section-cap")
        try:parsed=parser["parse_patch"](b)
        except Exception as e:raise Hold("stablehlo-role-patch-framing") from e
        need(type(parsed) is list and len(parsed)==1 and parsed[0]["path"]==path and parsed[0]["hunks"],
             "stablehlo-role-patch-framing")
        hunks=parsed[0]["hunks"]
        # Stock auto-generated diff -ruN may name both sides for a whole new
        # or deleted regular source instead of /dev/null. Source absence and
        # complete one-hunk pre/post images below remain mandatory.
        if kind=="modify" and pref==prefixes[1] and len(hunks)==1:
            f,t,bef,aft=hunks[0]
            if f==0 and not bef and t==1 and aft:kind="create";mode=0o400
            elif t==0 and not aft and f==1 and bef:kind="delete"
        results.append({"path":path,"kind":kind,"mode":mode,"hunks":hunks,"sectionPin":pin(b"".join(sec))})
    return results
def apply_section(old,s,parser):
    h=s["hunks"];kind=s["kind"]
    if kind in ("create","delete"):
        need(len(h)==1,"stablehlo-role-patch-whole-file")
        f,t,bef,aft=h[0]
        if kind=="create":
            need(old is None and f==0 and not bef and t==1 and bool(aft),"stablehlo-role-patch-create")
            new=b"\n".join(aft)+b"\n";need(0<len(new)<=FILE_CAP,"stablehlo-role-patch-file-cap")
            need(new.split(b"\n")==list(aft)+[b""],"stablehlo-role-patch-reverse")
        else:
            need(type(old) is bytes and f==1 and bool(bef) and t==0 and not aft and old==b"\n".join(bef)+b"\n",
                 "stablehlo-role-patch-delete");new=None
        return new,{"actualCompleteWholeFile":True,"actualReverseExact":True}
    need(type(old) is bytes and 0<len(old)<=FILE_CAP,"stablehlo-role-patch-input")
    try:
        new,fw=parser["exact_hunks"](old,h);rev,rv=parser["exact_hunks"](new,h,True)
    except Exception as e:raise Hold("stablehlo-role-patch-context") from e
    need(rev==old and 0<len(new)<=FILE_CAP,"stablehlo-role-patch-reverse")
    return new,{"actualForward":fw,"actualReverse":rv,"actualReverseExact":True}
def raw_row_shape(x,p):
    if x is None:return None
    need(type(x) is dict and x.get("path")==p and x.get("kind") in ("dir","file","hard","sym") and
         type(x.get("physicalIdentity")) is dict and stat_shape(x["physicalIdentity"].get("stat9")),"stablehlo-role-raw-row")
    s=x["physicalIdentity"]["stat9"];k=x["kind"]
    need(stat.S_ISDIR(s[2]) if k=="dir" else stat.S_ISLNK(s[2]) if k=="sym" else stat.S_ISREG(s[2]),"stablehlo-role-raw-row")
    if k in ("file","hard"):need(type(x.get("pin")) is list and len(x["pin"])==2 and x["pin"][0]==s[6] and
        type(x["pin"][1]) is str and re.fullmatch(r"[0-9a-f]{64}",x["pin"][1]),"stablehlo-role-raw-pin")
    if k!="sym":need(not s[2]&0o222,"stablehlo-role-raw-writable")
    return x
def patch_layers(stock,nested,held,raw_entry,read_raw,parser):
    """Only two exact pinned patch members. Read each touched preimage once;
    ordinary untouched known .td bodies are joined by sealed raw ledger pins."""
    need(type(held) is dict and set(held)=={"stock","nested"} and type(stock) is bytes and type(nested) is bytes and
         pin(stock)==LOCKS["stock"] and pin(nested)==LOCKS["nested"],"stablehlo-role-patch-pins")
    a=patch_binding(held["stock"],STOCK_MEMBER,LOCKS["stock"]);b=patch_binding(held["nested"],NESTED_MEMBER,LOCKS["nested"])
    layers=[patch_sections(stock,parser),patch_sections(nested,parser)]
    need(len(layers[0])==24 and all(x["path"]!="BUILD.bazel" for x in layers[0]) and
         {x["path"] for x in layers[1]}==NESTED_PATHS and len(layers[1])==5,"stablehlo-role-patch-roster")
    touched={x["path"] for layer in layers for x in layer};oldrows={};current={};modes={};reports=[]
    read_bytes=0
    def entry(p):return raw_row_shape(raw_entry(p),p)
    for n,layer in enumerate(layers):
        result=[]
        for s in layer:
            p=s["path"]
            if p not in oldrows:
                z=entry(p);oldrows[p]=z
                need(z is None or z["kind"] in ("file","hard"),"stablehlo-role-patch-raw-kind")
                if z is None:current[p]=None;modes[p]=None
                else:
                    mode=z["physicalIdentity"]["stat9"][2];modes[p]=0o500 if mode&0o111 else 0o400
                    need(0<z["pin"][0]<=FILE_CAP and read_bytes+z["pin"][0]<=COPY_CAP,"stablehlo-role-patch-input-cap")
                    data=read_raw(p,z);need(type(data) is bytes and pin(data)==z["pin"],"stablehlo-role-patch-input-pin")
                    read_bytes+=len(data);need(read_bytes<=COPY_CAP,"stablehlo-role-patch-input-cap");current[p]=data
            prior=current[p];output,rev=apply_section(prior,s,parser)
            if s["kind"]=="create":modes[p]=s["mode"]
            elif s["kind"]=="delete":modes[p]=None
            need(output is None or modes[p] in (0o400,0o500),"stablehlo-role-patch-mode")
            current[p]=output
            result.append({"path":p,"kind":s["kind"],"sectionPin":s["sectionPin"],"oldPin":None if prior is None else pin(prior),
                           "newPin":None if output is None else pin(output),"reverseProof":rev})
        reports.append({"layer":n+1,"patchPin":[LOCKS["stock"],LOCKS["nested"]][n],"rows":result})
    known=[["BUILD.bazel",LOCKS["buildRaw"],LOCKS["buildFinal"]]]+LOCKS["td"];anchors=[]
    for p,old,new in known:
        row=entry(p);need(row is not None and row["kind"] in ("file","hard") and row["pin"]==old,"stablehlo-role-known-raw-pin")
        final=pin(current[p]) if p in current and current[p] is not None else None if p in current else row["pin"]
        need(final==new,"stablehlo-role-known-final-pin")
        anchors.append({"path":p,"rawPin":old,"finalPin":final,"rawStat9":row["physicalIdentity"]["stat9"]})
    replacements={p:v for p,v in current.items() if v is not None};omitted={p for p,v in current.items() if v is None}
    need(set(replacements)|omitted==touched and all(oldrows[p] is not None for p in omitted) and
         sum(len(v) for v in replacements.values())<=COPY_CAP,"stablehlo-role-patch-output-cap")
    return {"replacements":replacements,"omitted":sorted(omitted),"modes":{p:modes[p] for p in replacements},
            "rawTouchedRows":oldrows,"patchAuthority":[a,b],"patchReports":reports,"knownSourceAnchors":anchors,
            "sameRunReadBytes":read_bytes}
def intersects(p,q):
    a,b=rel(p,True),rel(q,True);return a[:len(b)]==b or b[:len(a)]==a
def endpoint_shape(e,raw):
    need(type(e) is dict and set(e)=={"physicalRole","physicalRelative","physicalKind","actualResolvedStat9"} and
         e["physicalRole"]==RAW and e["physicalKind"] in ("dir","file","hard") and stat_shape(e["actualResolvedStat9"]),
         "stablehlo-role-alias-endpoint")
    p=named(raw,e["physicalRelative"]);s=e["actualResolvedStat9"]
    need((stat.S_ISDIR(s[2]) if e["physicalKind"]=="dir" else stat.S_ISREG(s[2])) and not s[2]&0o222,
         "stablehlo-role-alias-endpoint");return p
def raw_endpoint_rejoin(z,p,e,raw):
    q=endpoint_shape(e,raw);s=z["physicalIdentity"]
    if z["kind"]=="sym":need(s.get("actualResolvedRelative")==e["physicalRelative"] and s.get("actualResolvedStat9")==e["actualResolvedStat9"],"stablehlo-role-alias-raw-join")
    else:need(e["physicalRelative"]==p and e["physicalKind"]==z["kind"] and s["stat9"]==e["actualResolvedStat9"],"stablehlo-role-alias-raw-join")
    return q
def source_forest(job,run,patch_result,raw_receipt,raw_entry,raw_children,raw_endpoint,raw_symlinks):
    """Pure plan from same-run sealed raw archive role and exact patch replay.
    The sealed raw symlink index must be complete. Reject any raw symlink
    resolving across changed paths; no alias can expose superseded source."""
    j,raw,out=roots(job,run);rs=raw_receipt_shape(raw_receipt)
    edit=set(patch_result["replacements"]);omit=set(patch_result["omitted"]);touched=edit|omit
    need(edit and not(edit&omit),"stablehlo-role-forest-roster")
    def entry(p):return raw_row_shape(raw_entry(p),p)
    root=entry("");need(root is not None and root["kind"]=="dir" and root["physicalIdentity"]["stat9"]==rs,"stablehlo-role-root-rejoin")
    for p,z in patch_result["rawTouchedRows"].items():need(entry(p)==z,"stablehlo-role-touched-rejoin")
    for a in patch_result["knownSourceAnchors"]:
        z=entry(a["path"]);need(z is not None and z["pin"]==a["rawPin"] and
            z["physicalIdentity"]["stat9"]==a["rawStat9"],"stablehlo-role-known-raw-rejoin")
    links=raw_symlinks();need(type(links) is list and len(links)<=ENTRY_CAP,"stablehlo-role-symlink-index")
    seen=set()
    for p in links:
        rel(p);need(p not in seen,"stablehlo-role-symlink-index");seen.add(p);z=entry(p)
        need(z is not None and z["kind"]=="sym","stablehlo-role-symlink-index")
        e=raw_endpoint(p);raw_endpoint_rejoin(z,p,e,raw)
        need(not any(intersects(e["physicalRelative"],t) for t in touched),"stablehlo-role-symlink-crosses-patch")
    tuples={tuple(rel(p)) for p in touched};dirs={p[:i] for p in tuples for i in range(len(p))}
    need(len(dirs)<=DIR_CAP and not dirs&tuples,"stablehlo-role-dir-cap");rows=[];pb=ab=0
    for d in sorted(dirs,key=lambda p:(len(p),p)):
        parent="/".join(d);z=entry(parent)
        if z is None:found=set()
        else:
            need(z["kind"]=="dir","stablehlo-role-parent");children=raw_children(parent)
            need(type(children) is list and len(children)<=ENTRY_CAP and all(type(n) is str and len(rel(n))==1 for n in children) and
                 len(children)==len(set(children)),"stablehlo-role-roster")
            found=set(children)
        direct={p[len(d)] for p in dirs|tuples if len(p)==len(d)+1 and p[:-1]==d}
        for n in found|direct:
            p="/".join(d+(n,));need((entry(p) is not None)==(n in found),"stablehlo-role-child-rejoin")
        for n in sorted(found|direct):
            ps=d+(n,);p="/".join(ps)
            if p in omit:need(n in found,"stablehlo-role-omit");continue
            if ps in dirs:row={"path":p,"kind":"dir"}
            elif p in edit:
                row={"path":p,"kind":"file","pin":pin(patch_result["replacements"][p]),"mode":patch_result["modes"][p]}
            else:
                need(n in found,"stablehlo-role-roster");z=entry(p);e=raw_endpoint(p);q=raw_endpoint_rejoin(z,p,e,raw)
                need(not any(intersects(e["physicalRelative"],t) for t in touched),"stablehlo-role-alias-crosses-patch")
                row={"path":p,"kind":"sym","rawLink":str(q),"endpoint":e};ab+=len(str(q).encode("utf8"))
            rows.append(row);pb+=len(canon(row));need(len(rows)<=ENTRY_CAP and pb<=PLAN_CAP and ab<=ALIAS_CAP,"stablehlo-role-forest-cap")
    paths={r["path"]:r for r in rows};need(len(paths)==len(rows) and {k for k,r in paths.items() if r["kind"]=="file"}==edit and
         not set(paths)&omit and {tuple(rel(k)) for k,r in paths.items() if r["kind"]=="dir"}==dirs-{()},"stablehlo-role-forest-rejoin")
    plan={"schema":"lx-stablehlo-selected-role-plan-v1","job":str(j),"runIdentity":run,"rawRole":RAW,"finalRole":ROLE,
            "rawRoot":str(raw),"output":str(out),"rawRootStat9":rs,"expectedRows":sorted(rows,key=lambda r:r["path"]),
            "rawTouchedRows":patch_result["rawTouchedRows"],"selectedOnlyOmissions":sorted(omit),
            "patchAuthority":patch_result["patchAuthority"],"patchReports":patch_result["patchReports"],
            "knownSourceAnchors":patch_result["knownSourceAnchors"],"requiredReserveInsideExistingAggregate":RESERVE,
            "actualFullTargetAdmission":False}
    need(len(canon(plan))<=PLAN_CAP,"stablehlo-role-plan-cap");return plan
def materialize_selected(plan,prepared,raw_receipt,expected_plan_pin,raw_entry,raw_children,raw_endpoint,raw_symlinks,
                         raw_rejoin,patch_rejoin,endpoint_rejoin,guard,d,io,selected,reserved_bytes):
    """Future separately selected actual. Generic complete physical ledger
    writer follows; no fixed callback boolean alone grants authority."""
    need(selected is True and reserved_bytes==RESERVE and plan.get("schema")=="lx-stablehlo-selected-role-plan-v1" and
         plan.get("actualFullTargetAdmission") is False,"stablehlo-role-scope")
    j,raw,out=roots(plan["job"],plan["runIdentity"]);guard();tick(d)
    need(raw_rejoin() is True and patch_rejoin(prepared["patchAuthority"]) is True and
         st9(raw.lstat())==raw_receipt_shape(raw_receipt),"stablehlo-role-current-source-rejoin")
    need(pin(canon(plan))==expected_plan_pin and source_forest(str(j),plan["runIdentity"],prepared,raw_receipt,raw_entry,
         raw_children,raw_endpoint,raw_symlinks)==plan,"stablehlo-role-plan-rejoin")
    need(out.parent.resolve(strict=True)==out.parent and not os.path.lexists(out),"stablehlo-role-root")
    guard();tick(d);out.mkdir(mode=0o700)
    paths={r["path"]:r for r in plan["expectedRows"]}
    def endpoint(x):
        e=x["endpoint"];q=endpoint_shape(e,raw);guard();tick(d)
        need(endpoint_rejoin(e) is True and q.resolve(strict=True)==q and st9(q.lstat())==e["actualResolvedStat9"],
             "stablehlo-role-endpoint-rejoin");return q
    for p,x in sorted(paths.items(),key=lambda v:(len(rel(v[0])),v[0])):
        q=named(out,p);tick(d);need(q.parent.resolve(strict=True)==q.parent and not os.path.lexists(q),"stablehlo-role-new-path")
        if x["kind"]=="dir":q.mkdir(mode=0o700)
        elif x["kind"]=="file":
            v=prepared["replacements"][p];need(pin(v)==x["pin"] and x["mode"] in (0o400,0o500),"stablehlo-role-prepared-pin")
            io["write_new"](q,v,x["mode"],d,guard)
        else:
            ep=endpoint(x);need(str(ep)==x["rawLink"],"stablehlo-role-endpoint-rejoin");os.symlink(str(ep),q)
        guard();tick(d)
    for p in sorted([p for p,x in paths.items() if x["kind"]=="dir"],key=lambda q:(-len(rel(q)),q))+[""]:
        q=named(out,p);a=q.lstat();fd=os.open(q,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            need(st9(a)==st9(os.fstat(fd)) and q.resolve(strict=True)==q,"stablehlo-role-dir-rejoin")
            os.fchmod(fd,0o500);need(st9(os.fstat(fd))==st9(q.lstat()),"stablehlo-role-dir-rejoin");os.fsync(fd)
        finally:os.close(fd)
        guard();tick(d)
    expected={}
    for p in paths:
        z=rel(p);expected.setdefault("/".join(z[:-1]),set()).add(z[-1])
    actual=[];aliases=[];rb=copy_bytes=link_bytes=0
    for p,x in sorted({"":{"kind":"dir"},**paths}.items()):
        tick(d);q=named(out,p);a=q.lstat();k=x["kind"]
        sig={"stat9":st9(a),"actualResolvedRelative":None,"actualResolvedStat9":None};fp=rawlink=target=None
        if k=="dir":
            need(stat.S_ISDIR(a.st_mode) and stat.S_IMODE(a.st_mode)==0o500 and q.resolve(strict=True)==q,"stablehlo-role-dir-type")
            got=set()
            with os.scandir(q) as it:
                for e in it:got.add(e.name);need(len(got)<=ENTRY_CAP,"stablehlo-role-entry-cap");tick(d)
            need(got==expected.get(p,set()) and st9(a)==st9(q.lstat()),"stablehlo-role-roster")
        elif k=="file":
            fp,ss=io["stream_pin"](q,FILE_CAP,d,guard);need(fp==x["pin"] and ss==st9(a) and a.st_nlink==1 and
                 stat.S_ISREG(a.st_mode) and stat.S_IMODE(a.st_mode)==x["mode"],"stablehlo-role-file-rejoin")
            copy_bytes+=a.st_size
        else:
            ep=endpoint(x);e=x["endpoint"];rawlink=x["rawLink"];target=e["physicalRelative"]
            need(stat.S_ISLNK(a.st_mode) and os.readlink(q)==rawlink and q.resolve(strict=True)==ep and
                 st9(q.lstat())==st9(a) and st9(ep.lstat())==e["actualResolvedStat9"] and
                 a.st_size==len(rawlink.encode("utf8")),"stablehlo-role-alias-rejoin")
            sig.update(actualResolvedRelative=target,actualResolvedStat9=e["actualResolvedStat9"])
            alias={"logicalRole":ROLE,"logicalRelative":p,"physicalRole":RAW,"physicalRelative":target,
                   "aliasKind":"directory-prefix" if e["physicalKind"]=="dir" else "regular-leaf",
                   "rawLink":rawlink,"actualAliasStat9":st9(a),"actualResolvedStat9":e["actualResolvedStat9"]}
            aliases.append(alias);rb+=len(canon(alias));link_bytes+=a.st_size
        row={"path":p,"kind":k,"explicit":True,"pin":fp,"rawLink":rawlink,"relativeTarget":target,"physicalIdentity":sig}
        actual.append(row);rb+=len(canon(row))
        need(len(actual)<=ENTRY_CAP+1 and rb<=ROW_CAP and copy_bytes<=COPY_CAP and link_bytes<=ALIAS_CAP,"stablehlo-role-cap")
        guard();tick(d)
    need(len(actual)==len(paths)+1 and len(aliases)==sum(x["kind"]=="sym" for x in paths.values()) and
         not any(os.path.lexists(named(out,p)) for p in plan["selectedOnlyOmissions"]),"stablehlo-role-roster")
    guard();tick(d);need(raw_rejoin() is True and patch_rejoin(prepared["patchAuthority"]) is True and
         st9(raw.lstat())==plan["rawRootStat9"] and st9(out.lstat())==actual[0]["physicalIdentity"]["stat9"],"stablehlo-role-root-rejoin")
    guard();tick(d);return {"actualCompleteSelectedFinalPhysicalRows":actual,"actualExplicitCrossRoleAliasRows":aliases,
            "actualFinalRoleRootStat9":actual[0]["physicalIdentity"]["stat9"],"actualRetainedLogicalBytes":copy_bytes+link_bytes,
            "actualRequiredLedgerReserveInsideExistingAggregate":RESERVE,"actualRawRoleAndPatchAuthorityBeforeAfter":True,
            "actualGenericLedgerWriterStillRequired":True,"actualFullTargetAdmission":False,"actualContinuousQuotaOrFullFitClaim":False}
