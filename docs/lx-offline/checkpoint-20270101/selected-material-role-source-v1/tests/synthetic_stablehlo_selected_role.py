
import hashlib,stat,time,copy,difflib,json
A={};P={}
exec(compile(ADAPTER,"<inactive exact adapter>","exec"),A)
exec(compile(DONOR,"<inactive exact donor parser>","exec"),P)
assert A["DONOR_PARSER_PIN"]==[len(DONOR.encode()),hashlib.sha256(DONOR.encode()).hexdigest()]
assert A["LOCKS"]["stock"]==[266390,"bdde9343011171718e6d630dcf8ce646325dc0512a1b36a9aa0e9bc897435301"]
assert len(A["LOCKS"]["td"])==14 and A["RESERVE"]==128*(1<<20)
pin=A["pin"];TD=[r[0] for r in A["LOCKS"]["td"]]
raw={};final={}
tdchanged=set(TD[:4]);other=["stablehlo/other/f%02d.cc"%i for i in range(20)];stockpaths=sorted(tdchanged|set(other))
nestedpaths=sorted(A["NESTED_PATHS"])
for p in TD+other+nestedpaths+["docs/unchanged.txt","README.md"]:
    if p.endswith("SingleDeviceApi.cpp") or p.endswith("SingleDeviceWire.h"):continue
    raw[p]=("old source "+p+"\n").encode()
final=dict(raw)
def change(p):return ("new source "+p+"\n").encode()
def diff(p,x,y):
    head=("diff --git a/%s b/%s\n"%(p,p)).encode()
    if x is None:
        return head+b"new file mode 100644\n"+b"--- /dev/null\n"+("+++ b/"+p+"\n").encode()+b"@@ -0,0 +1 @@\n"+b"+"+y
    if y is None:
        return head+b"deleted file mode 100644\n"+("--- a/"+p+"\n").encode()+b"+++ /dev/null\n@@ -1 +0,0 @@\n"+b"-"+x
    return head+("--- a/"+p+"\n+++ b/"+p+"\n@@ -1 +1 @@\n").encode()+b"-"+x+b"+"+y
stock=[];nested=[];deleted=other[-1]
for p in stockpaths:
    y=None if p==deleted else change(p);stock.append(diff(p,raw[p],y))
    if y is None:final.pop(p)
    else:final[p]=y
for p in nestedpaths:
    x=final.get(p);y=change(p);nested.append(diff(p,x,y));final[p]=y
stock=b"".join(stock);nested=b"".join(nested)
# Override isolated fixture lock values only. This test does not fake a stock
# archive or a real role receipt and cannot admit production scope.
A["LOCKS"]={"stock":pin(stock),"nested":pin(nested),"buildRaw":pin(raw["BUILD.bazel"]),
            "buildFinal":pin(final["BUILD.bazel"]),"td":[[p,pin(raw[p]),pin(final[p])] for p in TD]}
def st(p,k,n=0):
    return [1,int(hashlib.sha256(p.encode()).hexdigest()[:8],16),stat.S_IFDIR|0o500 if k=="dir" else
            stat.S_IFLNK|0o777 if k=="sym" else stat.S_IFREG|0o400,1,1001,1001,n,1,2]
D={}
for p,v in raw.items():
    D[p]={"path":p,"kind":"file","pin":pin(v),"physicalIdentity":{"stat9":st(p,"file",len(v)),"actualResolvedRelative":None,"actualResolvedStat9":None}}
    z=p.split("/")
    for i in range(len(z)):
        x="/".join(z[:i])
        D[x]={"path":x,"kind":"dir","pin":None,"physicalIdentity":{"stat9":st(x,"dir"),"actualResolvedRelative":None,"actualResolvedStat9":None}}
def cert(member,v):
    return {"role":member[0],"relativePath":member[1],"pin":pin(v),"stat9":st(member[1],"file",len(v))}
held={"stock":cert(A["STOCK_MEMBER"],stock),"nested":cert(A["NESTED_MEMBER"],nested)}
receipt={"actualCompleteRawArchiveSourceTreeVerified":True,"actualScratchNoJournalRetained":True,
         "actualSameRunOfficialArchivePin":[100,A["RAW_ARCHIVE_SHA"]],"actualRawRootStat9":D[""]["physicalIdentity"]["stat9"]}
reads=[]
def entry(p):return D.get(p)
def read(p,z):reads.append(p);assert z==D[p];return raw[p]
def children(p):return sorted(k.rsplit("/",1)[-1] for k in D if k and k.rpartition("/")[0]==p)
def endpoint(p):
    z=D[p];phys=z["physicalIdentity"];q=phys["actualResolvedRelative"] if z["kind"]=="sym" else p
    r=D[q]
    return {"physicalRole":"stablehlo","physicalRelative":q,"physicalKind":r["kind"],"actualResolvedStat9":r["physicalIdentity"]["stat9"]}
def syms():return sorted(p for p,z in D.items() if z["kind"]=="sym")
patch=A["patch_layers"](stock,nested,held,entry,read,P)
assert len(reads)==len(set(reads))==27 and len(patch["replacements"])==28 and patch["omitted"]==[deleted]
assert all(final[p]==v for p,v in patch["replacements"].items()) and len(patch["knownSourceAnchors"])==15
assert len(patch["patchReports"][0]["rows"])==24 and len(patch["patchReports"][1]["rows"])==5
job="/synthetic/lx-bazel741-host-93"
def forest(e=entry,c=children,ep=endpoint,sl=syms,r=receipt,pr=patch):return A["source_forest"](job,"93",pr,r,e,c,ep,sl)
plan=forest();R={r["path"]:r for r in plan["expectedRows"]}
assert deleted not in R and R["docs"]["kind"]=="sym" and R["docs"]["endpoint"]["physicalRelative"]=="docs"
assert R["stablehlo/reference/SingleDeviceApi.cpp"]["kind"]=="file" and R["stablehlo/reference"]["kind"]=="dir"
assert plan["actualFullTargetAdmission"] is False and plan["rawRole"]=="stablehlo" and plan["finalRole"]=="stablehlo-selected"
checks=[]
def reject(label,fn,code):
    try:fn()
    except A["Hold"] as e:assert str(e)==code,(label,str(e),code);checks.append([label,code]);return
    raise AssertionError(label)
reject("wrong-full-patch-pin",lambda:A["patch_layers"](stock+b"\n",nested,held,entry,read,P),"stablehlo-role-patch-pins")
reject("wrong-patch-current-role",lambda:A["patch_layers"](stock,nested,{**held,"stock":{**held["stock"],"role":"other"}},entry,read,P),"stablehlo-role-patch-authority")
reject("wrong-raw-input-pin",lambda:A["patch_layers"](stock,nested,held,entry,lambda p,z:b"wrong\n",P),"stablehlo-role-patch-input-pin")
reject("duplicate-patch-section",lambda:A["patch_sections"](stock+diff(stockpaths[0],raw[stockpaths[0]],change(stockpaths[0])),P),"stablehlo-role-patch-roster")
reject("bad-relative-path",lambda:A["patch_sections"](diff("../outside",b"a\n",b"b\n"),P),"stablehlo-role-path")
amb=A["patch_sections"](diff("x",b"a\n",b"b\n"),P)[0]
reject("ambiguous-context",lambda:A["apply_section"](b"a\na\n",amb,P),"stablehlo-role-patch-context")
create=A["patch_sections"](diff("new",None,b"new\n"),P)[0]
reject("new-file-existing",lambda:A["apply_section"](b"old\n",create,P),"stablehlo-role-patch-create")
delete=A["patch_sections"](diff("old",b"old\n",None),P)[0]
reject("delete-not-complete",lambda:A["apply_section"](b"old\nextra\n",delete,P),"stablehlo-role-patch-delete")
reject("wrong-raw-archive",lambda:forest(r={**receipt,"actualSameRunOfficialArchivePin":[100,"0"*64]}),"stablehlo-role-raw-receipt")
reject("wrong-raw-sibling-endpoint",lambda:forest(ep=lambda p:{**endpoint(p),"physicalRelative":"README.md"} if p=="docs" else endpoint(p)),"stablehlo-role-alias-raw-join")
reject("wrong-raw-endpoint-role",lambda:forest(ep=lambda p:{**endpoint(p),"physicalRole":"llvm-raw"}),"stablehlo-role-alias-endpoint")
reject("missing-raw-listed-child",lambda:forest(c=lambda p:[x for x in children(p) if x!="BUILD.bazel"]),"stablehlo-role-child-rejoin")
bad=copy.deepcopy(patch);bad["rawTouchedRows"][stockpaths[0]]=None
reject("touched-source-identity-drift",lambda:forest(pr=bad),"stablehlo-role-touched-rejoin")
x="docs/link";target=stockpaths[0]
D[x]={"path":x,"kind":"sym","pin":None,"physicalIdentity":{"stat9":st(x,"sym",len(target)),"actualResolvedRelative":target,
       "actualResolvedStat9":D[target]["physicalIdentity"]["stat9"]}}
reject("indirect-raw-symlink-target-changed",forest,"stablehlo-role-symlink-crosses-patch")
print(json.dumps({"purePositive":4,"pureNegative":len(checks),"negativeRows":checks,"actualSynthetic24Stock5Nested":True,
                  "actualReadEachTouchedRawOnce":len(reads)>=27,"initialExactTouchedReads":27,"actualNewSelectedFiles":28,"actualOmitted":1,
                  "actualKnownAnchorRows":15,"actualSyntheticPlanRows":len(R),"actualNoFilesystemWriteNoMaterializerPositiveNoActor":True},separators=(",",":")))
