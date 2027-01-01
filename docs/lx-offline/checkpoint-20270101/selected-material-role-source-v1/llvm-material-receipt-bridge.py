"""Inactive selected LLVM target material source binding.
Never launches actors, compiler, network or source acquisition. Current
same-run controller owns receipt readback and exact selected stage contracts.
Role callbacks MUST be independently qualified current sealed material readers.
Raw patch bytes and generated header bytes are private same-run inputs, not
terminal/log payloads. Full material, source fit and actual aquery remain H.
"""
import hashlib,json,re,stat
from pathlib import Path,PurePosixPath
M=1<<20
G=1<<30
ARCHIVE_LOCKS={"xla":["11e9a568320cf7e7d61819620fd369927527ecefb68d5d1154b1521456bbdb72",None,536870912,False,"tar.gz"],"llvm-raw":["abd6f774f8580a9694dc847bd9ce624a4f3e8784543331a6255e2cc6967a6e41",None,1073741824,False,"tar.gz"],"stablehlo":["cba3932c3629f234669ae217cead380e34f7f06721a3ac0195f14c0f59cee962",None,134217728,False,"zip"],"com_google_absl":["0320586856674d16b0b7a4d4afb22151bdc798490bb7f295eddd8f6a62b46fea",None,67108864,False,"tar.gz"],"bazel_skylib":["74d544d96f4a5bb630d465ca8bbcfe231e3594e5aae57e1edbf17a6eb3ca2506",None,33554432,False,"tar.gz"],"rules_cc":["2037875b9a4456dce4a79d112a8ae885bbc4aad968e6587dca6e64f3a0900cdf",None,33554432,False,"tar.gz"],"platforms":["8150406605389ececb6da07cbcb509d5637a3ab9a24bc69b1101531367d89d74",None,33554432,False,"tar.gz"],"rules_python":["62ddebb766b4d6ddf1712f753dac5740bea072646f630eb9982caa09ad8a7687",None,67108864,False,"tar.gz"],"bazel_features":["4fd9922d464686820ffd8fcefa28ccffa147f7cdc6b6ac0d8b07fde565c65d66",None,33554432,False,"tar.gz"],"rules_license":["4531deccb913639c30e5c7512a054d5d875698daeb75d8cf90f284375fe7c360",None,33554432,True,"tar.gz"],"rules_java":["e81e9deaae0d9d99ef3dd5f6c1b32338447fe16d5564155531ea4eb7ef38854b",None,67108864,True,"tar.gz"],"rules_proto":["20b240eba17a36be4b0b22635aca63053913d5c1ee36e16be36499d167a2f533",None,33554432,True,"tar.gz"],"host-python311":["8b50a442b04724a24c1eebb65a36a0c0e833d35374dbdf9c9470d8a97b164cd9",None,134217728,True,"tar.gz"],"bazel":["c97f02133adce63f0c28678ac1f21d65fa8255c80429b588aeeba8a1fac6202b",59580428,59580428,False,"executable"],"sdk34":["b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4",192383077,192383077,False,"tar.gz"],"cmake":["3cb3dd247b6a1de2d0f4b20c6fd4326c9024e894cebc9dc8699758887e566ca7",55010952,55010952,False,"tar.gz"]}
PATCH_LOCKS=[["third_party/llvm/generated.patch",62575,"52541b80fd07ac12ad869c5fa4d30908366e1569217800bf81c6ba87dcbb3156"],["third_party/llvm/build.patch",1828,"b0eeee846f1cb2d0cd9028e2d90f10dd23699156748dd8eeceeb5967b1c47074"],["third_party/llvm/mathextras.patch",394,"923d4fde929d3893ba887002ce5eef27a08ade973f9f0f6524f43c46f76a7d1d"],["third_party/llvm/toolchains.patch",2477,"79a3d4c219f598ad393be42906f1d6b0419a0a389ead57fc69168b340ad8b919"],["third_party/llvm/zstd.patch",899,"a664b61f909b30ab4069c61ac9e89d46df32d929c7ffe0ab58e46b39c3f4f0ca"]]
HOST=frozenset(("bazel","rules_cc","platforms","bazel_skylib"))
REQUIRED=frozenset(k for k,v in ARCHIVE_LOCKS.items() if not v[3])
OPTIONAL=frozenset(k for k,v in ARCHIVE_LOCKS.items() if v[3])
LLVM_ROLES=("xla","llvm-raw","sdk34","cmake")
RESERVES={"patchedRawAndLedgers":128*M,"immutableStockOverlayAndLedgers":128*M,"finalSelectedRoleAndLedgers":128*M,"targetConfigureFamilyOutTmpControl":256*M}
class Hold(Exception):pass
def need(x,c):
    if not x:raise Hold(c)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def pin(b):return [len(b),hashlib.sha256(b).hexdigest()]
def pin_shape(p,cap):
    return type(p) is list and len(p)==2 and type(p[0]) is int and 0<p[0]<=cap and type(p[1]) is str and re.fullmatch(r"[0-9a-f]{64}",p[1]) is not None
def st_shape(s,kind,n=None,sealed=False):
    return (type(s) is list and len(s)==9 and all(type(x) is int and x>=0 for x in s) and
            (stat.S_ISDIR(s[2]) if kind=="dir" else stat.S_ISREG(s[2])) and
            (kind=="dir" or s[3]==1) and (n is None or s[6]==n) and (not sealed or not s[2]&0o222))
def rel(s):
    need(type(s) is str and re.fullmatch(r"[A-Za-z0-9_.+@~-]+(?:/[A-Za-z0-9_.+@~-]+)*",s)
         and len(s.encode("utf8"))<=4096,"llvm-stage-path")
    p=PurePosixPath(s);need(str(p)==s and all(x not in (".","..") for x in p.parts),"llvm-stage-path");return p
def root(s):
    need(type(s) is str and s.startswith("/"),"llvm-stage-root");rel(s[1:]);return Path(s)
def job_root(job,run_id):
    j=root(job);need(type(run_id) is str and re.fullmatch(r"[0-9]{1,20}",run_id) and j.name=="lx-bazel741-host-"+run_id,"llvm-stage-run")
    return j
def verify_material_result(mat,optional):
    """Exact source output schema of pinned raw acquisition V1.1.
    No claim independently authenticating a caller's receipt."""
    need(type(optional) in (tuple,list) and len(optional)==len(set(optional)) and set(optional)<=OPTIONAL,"llvm-stage-optional-roster")
    need(type(mat) is dict and mat.get("actualOneAcquisitionPerRole") is True and
         mat.get("actualFullTargetOverlayAndGeneratedConfigSeparateH") is True and
         mat.get("actualNoCompilerOrRepositoryFetchOrTargetGuestByAcquisition") is True,"llvm-stage-material")
    rows=mat.get("actualArchiveRoles")
    need(type(rows) is dict and set(rows)==REQUIRED|set(optional),"llvm-stage-material-roster")
    for role,proof in rows.items():
        want,n,cap,opt,kind=ARCHIVE_LOCKS[role]
        need(type(proof) is dict and proof.get("role")==role and pin_shape(proof.get("pin"),cap)
             and proof["pin"][1]==want and (n is None or proof["pin"][0]==n) and st_shape(proof.get("stat9"),"file",proof["pin"][0]),
             "llvm-stage-archive-pin")
        if role not in HOST:
            need(proof.get("actualSameRunOfficialArchivePin")==proof["pin"] and proof.get("actualCompleteRawArchiveSourceTreeVerified") is True
                 and proof.get("actualScratchNoJournalRetained") is True and proof.get("actualSourceArchiveTreeNotFinalOverlay") is True
                 and st_shape(proof.get("actualRawRootStat9"),"dir",sealed=True),"llvm-stage-raw-receipt")
            for p,s in (("actualScratchLedgerPin","actualScratchLedgerStat9"),("actualSealedRawTreeManifestPin","actualSealedRawTreeManifestStat9")):
                need(pin_shape(proof.get(p),256*M) and st_shape(proof.get(s),"file",proof[p][0],True),"llvm-stage-raw-receipt")
            need(type(proof.get("actualSealedRawTreeRows")) is int and 0<proof["actualSealedRawTreeRows"]<=400001,"llvm-stage-raw-receipt")
    counts=[mat.get(k) for k in ("actualWireBytes","actualExpandedFileBytes","actualRetainedLedgerLogicalBytes",
            "actualRetainedLedgerChargedBytes","actualAggregateExpandedAndLedgers")]
    need(all(type(v) is int and v>=0 for v in counts),"llvm-stage-material-count")
    wire,expanded,logical,charged,total=counts
    need(0<wire<=2*G and wire==sum(v["pin"][0] for v in rows.values()) and expanded>0 and 0<logical<=charged and total==expanded+charged
         and total+sum(RESERVES.values())<=6*G,"llvm-stage-material-reserve")
    stream,entries,dirs=(mat.get(k) for k in ("actualExpandedTarStreamBytes","actualArchiveEntryCount","actualImplicitDirectoryCount"))
    need(all(type(v) is int and v>=0 for v in (stream,entries,dirs)) and stream<=6*G+512*M and entries+dirs<=500000,
         "llvm-stage-material-count")
    return rows,total
def prepare_exact_target_prefix(job,run_id,current_material_pin,raw_controls,optional,controller,role_rejoin,read_leaf,selected):
    """One bounded existing material.json read via pinned controller read_json.
    Caller must bind run identity, material pin, exact optional roster and source
    callbacks in prior stage contract. No new acquisition or path derived from
    action graph. Returns fixed source-plan receipt plus private current LLVM/
    XLA patch inputs only; does not create anything."""
    need(selected is True and pin_shape(current_material_pin,M),"llvm-stage-scope")
    j=job_root(job,run_id);raw=root(raw_controls)
    need(raw.parent==j/"control" and raw.name not in ("material.json","network-closed.json"),"llvm-stage-control-root")
    material,mp=controller["read_json"](j/"control/material.json",M,current_material_pin)
    need(mp==current_material_pin,"llvm-stage-material-pin")
    records,total=verify_material_result(material,optional)
    for role in LLVM_ROLES:
        need(role_rejoin(role,records[role]) is True,"llvm-stage-current-role")
    patches={}
    for name,n,digest in PATCH_LOCKS:
        b=read_leaf("xla",name,[n,digest])
        need(type(b) is bytes and pin(b)==[n,digest],"llvm-stage-xla-patch")
        patches[name]=b
    need(role_rejoin("xla",records["xla"]) is True and role_rejoin("llvm-raw",records["llvm-raw"]) is True,
         "llvm-stage-current-role")
    # Keep archive role records private; source receipt contains only exact pins.
    receipt={"schema":"lx-selected-llvm-target-prefix-private-plan-v1","job":str(j),"runIdentity":run_id,
       "materialReceiptPin":mp,"rawControls":str(raw),"selectedOptionalRoles":sorted(optional),
       "currentRoleArchivePins":{k:records[k]["pin"] for k in LLVM_ROLES},
       "currentRawRoleReceiptPins":{k:pin(canon(records[k])) for k in LLVM_ROLES},
       "currentXlaPatchPins":{k:pin(v) for k,v in patches.items()},
       "actualExistingChargedMaterialBytes":total,"futurePrechargedRetainedRoleAndConfigureReserve":dict(RESERVES),
       "projectedChargedBytesInsideExistingSixGiB":total+sum(RESERVES.values()),
       "actualCurrentRoleRejoinBeforeSourceRead":True,"actualExactCurrentXlaPatchBytesPrivate":True,
       "actualFullTargetMaterialAdmission":False,"actualNoContinuousQuotaOrMeasuredFitClaim":True}
    return receipt,patches,records["llvm-raw"]
def required_tools_plan(prefix):
    """Metadata proposal only; source current roles verified but no actual
    SDK/CMake/Make executable identity or version actor by this function."""
    need(prefix.get("schema")=="lx-selected-llvm-target-prefix-private-plan-v1" and
         prefix.get("actualFullTargetMaterialAdmission") is False,"llvm-stage-prefix")
    j=job_root(prefix["job"],prefix["runIdentity"])
    sdk=j/"material/sdk34";cmake=j/"material/cmake/bin/cmake"
    return {"schema":"lx-llvm-target-config-required-tool-metadata-plan-v1","runIdentity":prefix["runIdentity"],
       "actualMaterialReceiptPin":prefix["materialReceiptPin"],
       "requiredExactMetadataRows":[
       {"role":"selected-cmake-version","argv":[str(cmake),"--version"],"expectedFirstLine":"cmake version 3.31.10","provider":"cmake"},
       {"role":"selected-sdk-clang-version","argv":[str(sdk/"bin/clang"),"--version"],"expectedVersion":"23.1.0-wasi-sdk","provider":"sdk34"},
       {"role":"selected-sdk-clangxx-version","argv":[str(sdk/"bin/clang++"),"--version"],"expectedVersion":"23.1.0-wasi-sdk","provider":"sdk34","preserveLexicalDriverAlias":True},
       {"role":"stock-host-make-version","argv":["/usr/bin/make","--version"],"expectedVersionGrammar":"GNU Make ASCII major.minor[.patch]","provider":"actual-root-owned-stock-host-only"}],
       "requiredCurrentControllerPython":{"path":"/usr/local/bin/python3.12","version":[3,12,16]},
       "requiredSdkP1ToolchainRelative":"share/cmake/wasi-sdk-p1.cmake","requiredSdkP1ToolchainPin":[1426,"6c99aa92231dbe32c0cba01974e3f4c8814454f13c5bc2dd5a7f5b7439cd5237"],
       "requiredSameRunActualCurrentOwnedReleaseAndExecutableIdentity":True,
       "noDuplicateMetadataIfAlreadyExactCurrentReceipt":True,"actualMetadataStartsByFormatter":0,
       "actualToolMetadataStillH":True,"actualFullTargetMaterialAdmission":False}
def bind_configured_source_bytes(prefix,plan,terminal,stage_pins,deadline,stock_rejoin,read_stock_leaf,formatter,selected_transform,selected):
    """Post-known-release descriptor readback only, never launches CMake.
    Caller must join exact selected configure plan/terminal pins to same-run
    prefix, actual source and tool metadata. Current stock callback uses
    exact immutable llvm-project-stock ledger only."""
    need(selected is True and prefix.get("schema")=="lx-selected-llvm-target-prefix-private-plan-v1" and
         prefix.get("actualFullTargetMaterialAdmission") is False,"llvm-stage-configured-input")
    j=job_root(prefix["job"],prefix["runIdentity"])
    need(type(stage_pins) is dict and set(stage_pins)=={"prefixReceiptPin","configPlanPin","configTerminalPin","patchedRawReceiptPin","toolReceiptPin","stockOverlayReceiptPin"}
         and all(pin_shape(v,M) for v in stage_pins.values()) and pin(canon(prefix))==stage_pins["prefixReceiptPin"]
         and pin(canon(plan))==stage_pins["configPlanPin"]
         and pin(canon(terminal))==stage_pins["configTerminalPin"] and plan.get("job")==str(j)
         and plan.get("runIdentity")==prefix["runIdentity"] and plan.get("materialReceiptPin")==prefix["materialReceiptPin"]
         and plan.get("patchedRawReceiptPin")==stage_pins["patchedRawReceiptPin"] and plan.get("toolReceiptPin")==stage_pins["toolReceiptPin"]
         and formatter["cmake_plan"](str(j),prefix["runIdentity"],prefix["materialReceiptPin"],stage_pins["patchedRawReceiptPin"],stage_pins["toolReceiptPin"])==plan
         and stock_rejoin(stage_pins["stockOverlayReceiptPin"]) is True,"llvm-stage-configured-input")
    # New formatter V1.2 captures exact five private data inputs from same reads.
    fixed,private=formatter["read_config_outputs"](plan,terminal,deadline,retain_generated_bytes=True)
    need(type(fixed) is dict and fixed.get("actualGenuineCMakeKnownReleaseBound") is True and
         fixed.get("actualFullTargetMaterialAdmission") is False,"llvm-stage-configured-input")
    stock={}
    for name,want in selected_transform["LOCKS"].items():
        b=read_stock_leaf("llvm-project-stock",name,want)
        need(type(b) is bytes and pin(b)==want,"llvm-stage-stock-leaf")
        stock[name]=b
    need(stock_rejoin(stage_pins["stockOverlayReceiptPin"]) is True,"llvm-stage-stock-rejoin")
    t=selected_transform["plan_configured_overlay"](stock,private,fixed,formatter,True)
    need(t.get("actualFullTargetMaterialAdmission") is False and t.get("actualStockRoleMustRemainImmutable") is True,
         "llvm-stage-selected-config")
    # Fixed receipt and private transformation bytes are distinct return values.
    fixed=dict(fixed);fixed["actualSameRunSelectedPrefixPin"]=pin(canon(prefix));fixed["actualSelectedConfigureStagePins"]=dict(stage_pins)
    return fixed,t
