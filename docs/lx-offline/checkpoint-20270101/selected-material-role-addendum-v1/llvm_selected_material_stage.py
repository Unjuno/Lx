"""Selected LLVM actual same-job material wiring. No actor on import."""
import hashlib,json,os,re,time
from pathlib import Path
M=1<<20
class Hold(Exception):pass
def need(c,k):
    if not c:raise Hold(k)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def pin(b):return [len(b),hashlib.sha256(b).hexdigest()]
def st9(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def pathparts(p):
    need(type(p) is str and (p=="" or re.fullmatch(r"[A-Za-z0-9_.+@~-]+(?:/[A-Za-z0-9_.+@~-]+)*",p)) and len(p.encode())<=4096,"llvm-stage-path")
    a=p.split("/") if p else [];need(len(a)<=128 and all(x not in (".","..") for x in a),"llvm-stage-path");return a
def join(a,b):return a+"/"+b if a else b
def tick(d):need(type(d) is int and time.monotonic_ns()<=d,"llvm-stage-deadline")
def logical_entry(reader,p,readers,d):
    """None only actual current held directory member absent, never generic H."""
    parts=pathparts(p);tick(d);row=reader.entry(p)
    if row is not None:
        with reader.held(p) as (_,current):
            need(current==row,"llvm-stage-entry")
            e=reader.logical_endpoint(p)
            need(reader.entry(p)==row and reader.endpoint_rejoin(e) is True,"llvm-stage-entry")
        return {"kind":row["kind"],"physicalKind":e["physicalKind"]}
    need(parts,"llvm-stage-entry");start=None
    for n in range(len(parts)-1,-1,-1):
        if reader.entry("/".join(parts[:n])) is not None:start=n;break
    need(start is not None,"llvm-stage-entry")
    for n in range(start,len(parts)):
        logical_parent="/".join(parts[:n]);ep=reader.logical_endpoint(logical_parent)
        need(ep["physicalKind"]=="dir" and ep["physicalRole"] in reader.row["actualAllowedAliasEndpointRoles"],"llvm-stage-entry")
        physical=readers[ep["physicalRole"]];pp=ep["physicalRelative"];child=join(pp,parts[n]);q=physical.entry(child)
        if q is None:
            with physical.held(pp) as (fd,parent):
                need(parent["kind"]=="dir" and parent["physicalIdentity"]["stat9"]==ep["actualResolvedStat9"] and physical.entry(child) is None,"llvm-stage-absence")
                try:os.stat(parts[n],dir_fd=fd,follow_symlinks=False)
                except FileNotFoundError:pass
                else:raise Hold("llvm-stage-absence")
                need(physical.entry(child) is None and reader.logical_endpoint(logical_parent)==ep and reader.endpoint_rejoin(ep) is True,"llvm-stage-absence")
            return None
        with physical.held(child) as (_,actual):
            need(actual==q,"llvm-stage-entry")
            result=reader.logical_endpoint("/".join(parts[:n+1]))
            need(reader.logical_endpoint(logical_parent)==ep and physical.entry(child)==q and reader.endpoint_rejoin(result) is True,"llvm-stage-entry")
            if q["kind"]!="sym":
                need(result=={"physicalRole":ep["physicalRole"],"physicalRelative":child,"physicalKind":q["kind"],
                              "actualResolvedStat9":q["physicalIdentity"]["stat9"]},"llvm-stage-entry")
        if n==len(parts)-1:return {"kind":q["kind"],"physicalKind":result["physicalKind"]}
    raise Hold("llvm-stage-entry")
def logical_callbacks(reader,readers,d):
    def entry(role,p):
        need(role==reader.role,"llvm-stage-role");return logical_entry(reader,p,readers,d)
    def children(role,p):
        need(role==reader.role,"llvm-stage-role");out=[]
        for n in reader.children(p):
            x=logical_entry(reader,join(p,n),readers,d);need(x is not None,"llvm-stage-child");out.append((n,x["kind"],x["physicalKind"]))
        return out
    def endpoint(role,p):
        need(role==reader.role,"llvm-stage-role");return reader.logical_endpoint(p)
    return entry,children,endpoint
def held_role_current(reader,d):
    """Small current held-role rejoin between full exact reader entry/finish."""
    tick(d);need(reader.db is not None and reader.root.resolve(strict=True)==reader.root and st9(reader.root.lstat())==list(reader.rootst),"llvm-stage-current")
    reader.db.check(d)
    with reader.held("") as (_,r):
        need(r["kind"]=="dir" and r["physicalIdentity"]["stat9"]==list(reader.rootst),"llvm-stage-current")
    m=reader.row["actualRoleRowsManifest"];need(st9(Path(m["path"]).lstat())==m["stat9"],"llvm-stage-current")
    tick(d);return True
def role_from_writer(owned,role,auth,wr,origin,allowed,mods,readers,guard,d):
    B=mods["selected_role_current_rejoin"];D=mods["selected_derived_role_reader"]
    need(role not in readers and type(allowed) is list and allowed==sorted(set(allowed)) and role in allowed and
         all(k==role or k in readers for k in allowed),"llvm-stage-roles")
    row,alias=B.derived_role(owned,role,auth,wr,allowed,"source",guard,d)
    need(row["actualCompleteCurrentRoleVerified"] is True,"llvm-stage-role")
    proof={"actualRole":role,"actualCurrentRole":row,"actualDerivedAliasManifest":alias,
           "actualRowsAuthority":auth,"actualWriterReceipt":wr,"actualMaterializerOrigin":origin}
    D.DerivedRoleReader(owned,role,row,alias,readers,guard,d);return proof
def prepare_llvm_patched(job,run_id,owned,llvm_raw_receipt,patch_bytes,mods,readers,L,guard,d,selected,reserve_output):
    need(selected is True and owned==job/"control/raw-material-controls" and
         "llvm-raw" in readers and "xla" in readers and reserve_output(640*M) is True,"llvm-stage-prepare")
    xla=readers["xla"];raw=readers["llvm-raw"];need(held_role_current(xla,d) and held_role_current(raw,d),"llvm-stage-current")
    def xla_leaf(role,p):
        need(role=="xla","llvm-stage-role");return xla.entry(p)
    def xla_current():return held_role_current(xla,d)
    R=mods["llvm_patched_raw"];F=mods["llvm_target_formatter"];G=mods["sealed_material_role_writer"];C=mods["llvm_sparse_role_current"]
    v=R.derive_selected_patched_raw(str(job),run_id,str(owned),str(owned),llvm_raw_receipt,patch_bytes,
                                    vars(F),guard,d,True,640*M,True,xla_leaf,xla_current,G,C,raw)
    need(v["actualFullTargetAdmission"] is False and v["actualRawRoleReceiptRejoined"] is True,"llvm-stage-prepare")
    proof=role_from_writer(owned,"llvm-raw-patched",v["actualRoleRowsAuthority"],v["actualCurrentGenericWriterReceipt"],
                           v["actualMaterializerOrigin"],["llvm-raw","llvm-raw-patched","xla"],mods,readers,guard,d)
    p=L.save_json(job/"control/llvm-patched-role-proof.json",proof,M);need(p==pin(canon(proof)),"llvm-stage-patched-proof");return proof,p
def seal_sparse_role(job,owned,role,rows,aliases,origin,allowed,mods,readers,prior_current,guard,d,selected,reserve_output):
    need(selected is True and role in ("llvm-project-stock","llvm-project") and reserve_output(128*M) is True,"llvm-stage-role")
    C=mods["llvm_sparse_role_current"];G=mods["sealed_material_role_writer"]
    auth=C.authority(job,role,rows,aliases,pin(canon(origin)))
    wr=G.write_role(owned,role,Path(auth["actualRoot"]),rows,aliases,auth,
        lambda dd:C.verify_current(job,role,rows,aliases,auth,prior_current,guard,dd),guard,d,128*M)
    return role_from_writer(owned,role,auth,wr,origin,allowed,mods,readers,guard,d)

def prepare_stock_llvm(job,run_id,owned,mods,readers,controller,python_identity,python_identity_pin,L,
                       family_cpu,guard,d,selected,reserve_output):
    """Actual stock overlay direct actor and exact known-release topology."""
    need(selected is True and "llvm-raw-patched" in readers,"llvm-stage-stock")
    patched=readers["llvm-raw-patched"];entry,children,endpoint=logical_callbacks(patched,readers,d)
    O=mods["llvm_stock_overlay"];Actor=mods["llvm_stock_overlay_actor"];src={}
    def source(role,p):
        need(role==patched.role and p in (O.SCRIPT,"llvm/CMakeLists.txt","cmake/Modules/LLVMVersion.cmake"),"llvm-stage-source")
        if p not in src:src[p]=patched.read_logical(p)
        return src[p]
    plan=O.stock_overlay_plan(str(job),run_id,children,endpoint,source)
    pp=L.save_json(job/"control/llvm-project-stock-plan.json",plan,16*M);need(pp==pin(canon(plan)),"llvm-stage-stock-plan")
    script=src[O.SCRIPT];se=patched.logical_endpoint(O.SCRIPT);sr=readers[se["physicalRole"]].entry(se["physicalRelative"])
    need(sr["pin"]==list(O.SCRIPT_PIN) and pin(script)==sr["pin"],"llvm-stage-source")
    def current_source(plan_pin,py_pin):
        need(plan_pin==pp and py_pin==python_identity_pin and held_role_current(patched,d) and patched.endpoint_rejoin(se) and
             patched.logical_endpoint(O.SCRIPT)==se,"llvm-stage-stock-current")
        return True
    t=Actor.run_stock_overlay(job,plan,pp,script,O.SCRIPT_PIN,python_identity,python_identity_pin,controller,L,family_cpu,
                             current_source,reserve_output,d,True)
    tp=L.save_json(job/"control/llvm-project-stock-terminal.json",t,M)
    if t.get("status")!="GO":return {"status":"H","actualKnownOwnedRelease":t.get("unknownRelease") is False,"actualStockOverlayTerminalPin":tp}
    need(t.get("actualStockOverlayPlanPin")==pp and t.get("actualPhysicalOverlayInventoryStillRequired") is True,"llvm-stage-stock-terminal")
    v=O.verify_stock_overlay(plan,t,guard,d,mods["llvm_patched_raw"].write_new)
    origin={"actualStockOverlayPlanPin":pp,"actualStockOverlayTerminalPin":tp,
            "actualStockDerivedMetadataPins":v["actualStockDerivedMetadataPins"],"actualStockOverlayLogicalBytes":v["actualStockOverlayLogicalBytes"],
            "actualFullTargetAdmission":False}
    proof=seal_sparse_role(job,owned,"llvm-project-stock",v["actualCompleteStockOverlayPhysicalRows"],v["actualExplicitCrossRoleAliasRows"],
        origin,["llvm-project-stock","llvm-raw","llvm-raw-patched","xla"],mods,readers,
        lambda:current_source(pp,python_identity_pin),guard,d,True,reserve_output)
    rp=L.save_json(job/"control/llvm-stock-role-proof.json",proof,M);need(rp==pin(canon(proof)),"llvm-stage-stock-proof")
    return {"status":"GO","actualKnownOwnedRelease":True,"actualStockOverlayTerminalPin":tp,"actualStockRoleProofPin":rp,"actualStockRoleProof":proof}
def finalize_llvm_and_sdk(job,run_id,owned,mods,readers,prefix,plan,terminal,stage_pins,tools,tools_pin,
                          family_release,family_release_pin,eh,eh_pin,config_source,L,guard,d,selected,reserve_output):
    """After actual genuine CMake family known release, same-buffer config
    source inputs and final sparse LLVM + SDK wrapper. No new CMake/native actor."""
    need(selected is True and "llvm-project-stock" in readers and "llvm-raw-patched" in readers and "sdk34" in readers and
         stage_pins["toolReceiptPin"]==tools_pin and pin(canon(tools))==tools_pin and
         family_release.get("schema")=="lx-llvm-target-known-genuine-configure-family-release-v1" and
         family_release.get("terminalPin")==stage_pins["configTerminalPin"] and
         family_release.get("actualOneGenuineConfigureRootKnownRelease") is True and
         family_release.get("actualGeneratedOutputsStillNeedExactBridgeRead") is True,"llvm-stage-final")
    for name,obj,p,cap in (("llvm-target-prefix.json",prefix,stage_pins["prefixReceiptPin"],M),
        ("llvm-target-config-plan.json",plan,stage_pins["configPlanPin"],M),("llvm-target-config-terminal.json",terminal,stage_pins["configTerminalPin"],M),
        ("llvm-current-tool-metadata.json",tools,tools_pin,M),("llvm-target-config-known-release.json",family_release,family_release_pin,M)):
        v,x=L.read_json(job/"control"/name,cap,p);need(v==obj and x==p and pin(canon(v))==p,"llvm-stage-final-current")
    launch,lp=L.read_json(job/"control/llvm-target-config-launch.json",M,family_release["launchPin"])
    need(lp==family_release["launchPin"] and launch.get("genuinePlan")==plan and launch.get("genuinePlanPin")==stage_pins["configPlanPin"] and
         launch.get("toolReceiptPin")==tools_pin and launch.get("patchedRawReceiptPin")==stage_pins["patchedRawReceiptPin"] and
         launch.get("stockOverlayReceiptPin")==stage_pins["stockOverlayReceiptPin"],"llvm-stage-family-current")
    for role,name,k in (("llvm-raw-patched","llvm-patched-role-proof.json","patchedRawReceiptPin"),
                        ("llvm-project-stock","llvm-stock-role-proof.json","stockOverlayReceiptPin")):
        v,p=L.read_json(job/"control"/name,M,stage_pins[k]);need(v["actualCurrentRole"]==readers[role].row and
            v["actualRole"]==role and p==stage_pins[k] and held_role_current(readers[role],d),"llvm-stage-final-current")
    stock=readers["llvm-project-stock"];entry,children,endpoint=logical_callbacks(stock,readers,d)
    bridge=mods["llvm_material_bridge"];formatter=mods["llvm_target_formatter"];selected_overlay=mods["llvm_selected_overlay"]
    finalmod=mods["llvm_final_role"];sdkmod=mods["sdk_selected_wrapper"];meta=mods["llvm_sdk_current_metadata"]
    def stock_current(p):
        need(p==stage_pins["stockOverlayReceiptPin"] and held_role_current(stock,d),"llvm-stage-stock-current");return True
    def read_stock(role,p,want):
        need(role==stock.role,"llvm-stage-role");b=stock.read_logical(p);need(tuple(pin(b))==tuple(want),"llvm-stage-stock-read");return b
    fixed,transform=bridge.bind_configured_source_bytes(prefix,plan,terminal,stage_pins,d,stock_current,read_stock,
                                                        vars(formatter),vars(selected_overlay),True)
    fp=L.save_json(job/"control/llvm-target-config-fixed.json",fixed,M);need(fp==pin(canon(fixed)),"llvm-stage-config")
    fplan=finalmod.plan_final_source_role(str(job),run_id,transform,entry,children,endpoint)
    fpin=L.save_json(job/"control/llvm-project-final-plan.json",fplan,16*M);need(fpin==pin(canon(fplan)),"llvm-stage-final-plan")
    need(reserve_output(finalmod.RESERVE) is True,"llvm-stage-final-reserve")
    v=finalmod.materialize_final_source_role(fplan,transform,True,finalmod.RESERVE,fpin,entry,children,endpoint,
               lambda:stock_current(stage_pins["stockOverlayReceiptPin"]),stock.endpoint_rejoin,guard,d,vars(mods["llvm_patched_raw"]))
    origin={"actualFinalRolePlanPin":fpin,"actualTargetConfigFixedPin":fp,"actualFinalRootStat9":v["actualFinalRoleRootStat9"],
            "actualNoCanonicalSourceGeneratedOutputCollision":v["actualNoCanonicalSourceGeneratedOutputCollision"],"actualFullTargetAdmission":False}
    proof=seal_sparse_role(job,owned,"llvm-project",v["actualCompleteSelectedFinalPhysicalRows"],v["actualExplicitCrossRoleAliasRows"],
          origin,["llvm-project","llvm-project-stock","llvm-raw","llvm-raw-patched","xla"],mods,readers,
          lambda:stock_current(stage_pins["stockOverlayReceiptPin"]),guard,d,True,reserve_output)
    def config_rejoin(p,x):
        z,q=L.read_json(job/"control/llvm-target-config-fixed.json",M,p);return z==x and q==p
    def tool_rejoin(p,x):
        z,q=L.read_json(job/"control/llvm-current-tool-metadata.json",M,p);return z==x and q==p and p==tools_pin
    sdk_reader=readers["sdk34"];md,mp=meta.current_sdk_metadata(job,run_id,fixed,fp,tools,tools_pin,sdk_reader,sdkmod,config_rejoin,tool_rejoin,d,True)
    need(L.save_json(job/"control/llvm-target-sdk-metadata.json",md,M)==mp,"llvm-stage-sdk")
    sdk_plan,_=sdkmod.plan(job,sdk_reader,config_source,md,mp,eh,eh_pin,d)
    need(reserve_output(128*M) is True,"llvm-stage-sdk-reserve")
    auth,wr,p=sdkmod.materialize(job,sdk_reader,config_source,md,mp,eh,eh_pin,sdk_plan,owned,guard,d)
    need(p==sdk_plan,"llvm-stage-sdk")
    sdkproof=role_from_writer(owned,"lx_wasi_sdk34",auth,wr,
       {"actualTargetConfigFixedPin":fp,"actualSDKMetadataPin":mp,"actualSDKWrapperPlanPin":pin(canon(p)),
        "actualNoMacroOrTargetNativeExecutionClaim":True},["lx_wasi_sdk34","sdk34"],mods,readers,guard,d)
    return {"actualLLVMFinalRoleProof":proof,"actualSDKWrapperRoleProof":sdkproof,
            "actualTargetConfigFixedPin":fp,"actualSameRunSDKMetadataPin":mp,"actualFullTargetAdmission":False}
