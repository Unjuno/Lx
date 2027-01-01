#!/usr/bin/env python3
"""Exact stock Bazel install as actual logical source provider, not a copy.

Only role bazel-install uses original stock mode/timestamp semantics. Its
prior successful bootstrap exact SHA tree, plan, provider identity and
known release are non-substitutable. Stock semantics permit only selected
install root timestamp refresh; file/subdir identities remain exact.
The metadata ledger alone is sealed. No source chmod, traversal of arbitrary
links, native execution, or new body hash/continuous writer proof.
"""
import hashlib,json,os,stat
from pathlib import Path
from stock_bootstrap_boundaries import need,tick,st9,canonical_pin
from preowned_install_handoff import expected_tree,rejoin_tree,rejoin_bootstrap_binary,root_static
import sealed_material_role_writer as W
from aquery_logical_point_lookup import SealedDB,decode_row,SOURCE_SQL
from target_raw_material_ledger import path_pin
M=1024*1024;ROLE="bazel-install"
def cp(v,cap=16*M):return canonical_pin(v,cap)
def context(job,plan,receipt,rpin,terminal):
    install=job/"bootstrap/out/install";binary=job/"material/bazel.archive"
    need(job.is_absolute() and job.resolve(strict=True)==job and
         cp(receipt)==rpin and terminal.get("status")=="GO" and
         type(terminal.get("rootStarts")) is int and terminal.get("rootStarts")==1 and
         type(terminal.get("rootRC")) is int and terminal.get("rootRC")==0 and
         terminal.get("rootPIDFDReady") is True and terminal.get("rootDirectOwnedWait") is True and
         terminal.get("ownedForestEmptyAndECHILD") is True and terminal.get("baselineRestored") is True and
         terminal.get("unknownRelease") is False and type(terminal.get("actualExactFinalThreadBaselineMatches")) is int and terminal.get("actualExactFinalThreadBaselineMatches")==2 and
         terminal["actualBootstrapPlanPin"]==receipt["actualBootstrapPlanPin"] and
         terminal["actualExactStreamedInstallManifestPin"]==receipt["actualExactStreamedInstallManifestPin"] and
         receipt.get("actualKnownOwnedBootstrapRelease") is True,
         "stock-role-proof")
    return {"actualInstall":str(install),"actualBinary":str(binary),"actualPlanPin":cp(plan,M),
            "actualInstallReceiptPin":rpin,"actualTerminalPin":cp(terminal,M),"actualStockProviderNotCopied":True}
def current(job,plan,receipt,rpin,terminal,d):
    q=context(job,plan,receipt,rpin,terminal)
    install=Path(q["actualInstall"]);binary=Path(q["actualBinary"])
    need(rejoin_bootstrap_binary(binary,plan,receipt,rpin,install,d),"stock-role-proof")
    r=rejoin_tree(install,receipt,d,True);need(r.get("actualCompletePreownedInstallStatRejoin") is True,"stock-role-proof")
    return q,r
def rows(receipt,recorded_root):
    fs,ds,_=expected_tree(receipt);need(root_static(recorded_root)==root_static(ds[()]),"stock-role-proof")
    values=[]
    for p in sorted(set(fs)|set(ds)):
        path="/".join(p)
        if p in fs:kind="file";v,s=fs[p]
        else:kind="dir";v=None;s=recorded_root if not p else ds[p]
        values.append({"path":path,"kind":kind,"explicit":True,"pin":v,"rawLink":None,"relativeTarget":None,
               "physicalIdentity":{"stat9":list(s),"actualResolvedRelative":None,"actualResolvedStat9":None}})
    values.sort(key=lambda x:x["path"]);need(0<len(values)<=W.MAX_ROWS,"stock-role-cap")
    return values
def authority(job,ctx,inventory,receipt):
    z=rows(receipt,inventory["actualPreownedInstallCurrentRootStat9"])
    raw=b"".join(W.canonical(x)+b"\n" for x in z)
    need(0<len(raw)<=W.JSONCAP,"stock-role-cap")
    a={"actualRoot":ctx["actualInstall"],"actualRootStat9":inventory["actualPreownedInstallCurrentRootStat9"],
       "actualCompleteRows":len(z),"actualCompleteAliases":0,
       "actualCompleteRowsJSONLPin":[len(raw),hashlib.sha256(raw).hexdigest()],
       "actualCompleteAliasesJSONLPin":[0,hashlib.sha256(b"").hexdigest()],
       "actualExactStockInstallContextPin":cp(ctx,M),"actualVerifiedStockProviderTreeNotCopy":True}
    return a,z
def create(owned,job,plan,receipt,rpin,terminal,guard,d):
    ctx,obs=current(job,plan,receipt,rpin,terminal,d)
    a,z=authority(job,ctx,obs,receipt);apin=cp(a,M)
    def rejoin(deadline):
        c,r=current(job,plan,receipt,rpin,terminal,deadline)
        need(c==ctx and r["actualPreownedInstallCurrentRootStat9"]==a["actualRootStat9"],"stock-role-proof")
        return {"actualCompleteCurrentRoleVerified":True,"actualRoleRowsAuthorityPin":apin,
                "actualExactStockInstallContextPin":cp(ctx,M)}
    result=W.write_role(owned,ROLE,Path(a["actualRoot"]),iter(z),iter(()),a,rejoin,guard,d,W.RESERVE)
    row={**result["actualRoleLedger"],"actualRoleRoot":a["actualRoot"],"actualRoleRootStat9":a["actualRootStat9"],
         "actualRoleTreeRows":a["actualCompleteRows"],"actualRoleRowsManifest":result["actualDerivedRoleRowsManifest"],
         "actualRolePriorReceiptPin":cp(result),"actualArtifactLeafKind":"source","actualStockSdkProvider":False,
         "actualAllowedAliasEndpointRoles":[ROLE],"actualStockInstallContextPin":cp(ctx,M),
         "actualStockInstallRowsAuthorityPin":apin,"actualStockInstallRootTimestampOnlyReusePermitted":True}
    verify(owned,row,job,plan,receipt,rpin,terminal,a,result,guard,d)
    return row,result["actualExplicitAliasManifest"],a,result

def verify(owned,row,job,plan,receipt,rpin,terminal,a,result,guard,d):
    ctx,actual=current(job,plan,receipt,rpin,terminal,d);recorded=row["actualRoleRootStat9"]
    need(row["actualRoleRoot"]==ctx["actualInstall"]==a["actualRoot"] and recorded==a["actualRootStat9"] and
         root_static(recorded)==root_static(actual["actualPreownedInstallCurrentRootStat9"]) and
         row["actualStockInstallContextPin"]==cp(ctx,M)==a["actualExactStockInstallContextPin"] and
         row["actualStockInstallRowsAuthorityPin"]==cp(a,M)==result["actualRoleRowsAuthorityPin"] and
         row["actualRolePriorReceiptPin"]==cp(result) and row["actualRoleLedgerKind"]=="derived" and
         row["actualArtifactLeafKind"]=="source" and row["actualStockSdkProvider"] is False and
         row["actualAllowedAliasEndpointRoles"]==[ROLE] and row["actualStockInstallRootTimestampOnlyReusePermitted"] is True and
         row["actualCompleteCurrentRoleVerified"] is True and result["actualNoGraphPathOrNewProvider"] is True and
         all(result[k].get("actualCompleteCurrentRoleVerified") is True and result[k]["actualRoleRowsAuthorityPin"]==cp(a,M)
             for k in ("actualPriorCurrentRootRejoinBefore","actualPriorCurrentRootRejoinAfter")),"stock-role-proof")
    for k,v in result["actualRoleLedger"].items():need(row[k]==v,"stock-role-proof")
    z=rows(receipt,recorded);raw=b"".join(W.canonical(x)+b"\n" for x in z)
    m=row["actualRoleRowsManifest"];mp=Path(m["path"]);dp=Path(row["actualLedgerPath"])
    need(row["actualRoleTreeRows"]==a["actualCompleteRows"]==len(z) and a["actualCompleteAliases"]==0 and
         result["actualExplicitAliasManifest"]["actualAliasManifestRows"]==0 and
         result["actualExplicitAliasManifest"]["actualAliasManifestPin"]==a["actualCompleteAliasesJSONLPin"]==[0,hashlib.sha256(b"").hexdigest()] and
         m==result["actualDerivedRoleRowsManifest"] and m["pin"]==a["actualCompleteRowsJSONLPin"]==[len(raw),hashlib.sha256(raw).hexdigest()] and
         0<len(raw)<=W.JSONCAP and mp==owned/(ROLE+".raw-tree.jsonl") and dp==owned/(ROLE+".sqlite") and
         0<row["actualLedgerPin"][0]<=W.DBCAP and dp.lstat().st_blocks*512<=W.DBCAP and mp.lstat().st_blocks*512<=W.JSONCAP,
         "stock-role-proof")
    p,s=path_pin(mp,W.JSONCAP,d,guard);need(p==m["pin"] and s==m["stat9"],"stock-role-proof")
    db=SealedDB(row,d,guard,True)
    try:
        need(db.c.execute("SELECT COUNT(*) FROM entries").fetchone()==(len(z),),"stock-role-proof")
        for x in z:
            tick(d);v=decode_row(db.c.execute(SOURCE_SQL,(x["path"],)).fetchone(),x["path"])
            need(v is not None and v["kind"]==x["kind"] and v["explicit"]==1 and v["pin"]==x["pin"] and
                 v["raw"] is None and v["target"] is None and v["physical"]==x["physicalIdentity"],"stock-role-proof")
        db.check(d)
    finally:db.close()
    endctx,end=current(job,plan,receipt,rpin,terminal,d)
    need(endctx==ctx and end["actualPreownedInstallCurrentRootStat9"]==actual["actualPreownedInstallCurrentRootStat9"],"stock-role-proof")
    guard();tick(d)
    return {"actualCompleteCurrentRoleVerified":True,"actualRoleRootStat9":recorded,
            "actualObservedCurrentStockRootStat9":end["actualPreownedInstallCurrentRootStat9"],
            "actualCurrentLedgerPin":row["actualLedgerPin"],"actualCurrentRoleRowsManifestPin":p,
            "actualCurrentRosterRows":len(z),"actualCurrentDirectoryRows":end["actualRejoinedDirectoryRows"],
            "actualCurrentFileOrHardlinkRows":end["actualRejoinedFileRows"],"actualCurrentSymlinkRows":0,
            "actualExactStockInstallReceiptPin":rpin,"actualStockModeNoChmod":True,
            "actualSymlinkBodyTraversal":False,"actualNewMemberBytesHash":False}
