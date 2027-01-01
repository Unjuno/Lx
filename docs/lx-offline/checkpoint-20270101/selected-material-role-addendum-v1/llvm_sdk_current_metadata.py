"""Same-run actual {C,CXX} configure metadata -> exact SDK wrapper input.
Inactive source. No native invocation, no current role creation on import.
The actual raw SDK directory endpoints are rejoined once by sdk_selected_wrapper.plan.
"""
import hashlib,json,re,stat
from pathlib import Path
M=1<<20
class Hold(Exception):pass
def need(x,c):
    if not x:raise Hold(c)
def pin(b):return [len(b),hashlib.sha256(b).hexdigest()]
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def ispin(x,cap=16*M):
    return type(x) is list and len(x)==2 and type(x[0]) is int and 0<x[0]<=cap and type(x[1]) is str and re.fullmatch("[0-9a-f]{64}",x[1]) is not None
def current_sdk_metadata(job,run_id,config,config_pin,tools,tools_pin,reader,wrapper,config_rejoin,tool_rejoin,d,selected):
    """config is the actual bridge fixed receipt saved after known release.
    No source-derived proof, synthetic plan or prior public SDK version can
    satisfy the same-run joined configuration and current tool metadata.
    """
    need(selected is True and isinstance(job,Path) and job.name=="lx-bazel741-host-"+run_id and
         type(run_id) is str and re.fullmatch("[0-9]{1,20}",run_id) is not None and
         ispin(config_pin) and ispin(tools_pin) and pin(canon(config))==config_pin and pin(canon(tools))==tools_pin and
         tools.get("job")==str(job) and tools.get("runIdentity")==run_id and tools.get("actualAllFourKnownRelease") is True and
         config.get("actualGenuineCMakeKnownReleaseBound") is True and config.get("actualPhysicalABIPointer4LittleEndian") is True and
         config.get("actualTargetABIArtifactsWasmHeaderOnly") is False and config.get("actualWasip1PreprocessorMacroVerified") is False and
         config.get("actualFullTargetMaterialAdmission") is False and
         config.get("actualSelectedConfigureStagePins",{}).get("toolReceiptPin")==tools_pin and
         config_rejoin(config_pin,config) is True and tool_rejoin(tools_pin,tools) is True,"sdk-config-current")
    need(reader.role=="sdk34" and reader.root==job/"material/sdk34" and
         reader.row.get("actualStockSdkProvider") is True and reader.row.get("actualSameRunOfficialArchivePin")==wrapper.SDKPIN and
         reader.before.get("actualCompleteCurrentRoleVerified") is True,"sdk-config-reader")
    need(type(config.get("actualGeneratedCompilerDataAndVerboseIncludes")) is dict and
         set(config["actualGeneratedCompilerDataAndVerboseIncludes"])=={"C","CXX"} and
         type(config.get("actualCompilerVerboseIncludeLog")) is dict and set(config["actualCompilerVerboseIncludeLog"])=={"C","CXX"},
         "sdk-config-current")
    rows=tools.get("actualSameRunExactMetadataRoles");need(type(rows) is list and len(rows)==4,"sdk-config-tools")
    for lang,role,name in (("C","selected-sdk-clang-version","clang"),("CXX","selected-sdk-clangxx-version","clang++")):
        current=config["actualGeneratedCompilerDataAndVerboseIncludes"][lang];log=config["actualCompilerVerboseIncludeLog"][lang]
        command=log.get("actualABICompileCommand",{});lex=str(reader.root/"bin"/name);sysroot=str(reader.root/"share/wasi-sysroot")
        match=[row for row in rows if row.get("role")==role]
        need(len(match)==1 and current.get("compilerPath")==lex and current.get("compilerId")=="Clang" and current.get("compilerVersion")=="23.1.0" and
             type(current.get("pointerBytes")) is int and current["pointerBytes"]==4 and current.get("byteOrder")=="LITTLE_ENDIAN" and
             ispin(current.get("physicalABIPin"),4*M) and ispin(current.get("compilerDataPin"),256*1024) and
             log.get("actualParsedVerboseCompilerIncludeRV")=="done" and log.get("actualGeneratedOrderedSubsetOfVerbose") is True and
             log.get("generatedImplicitDirs")==current.get("implicitIncludeDirectories") and
             type(command.get("actualAbiTryCompileExitCode")) is int and command["actualAbiTryCompileExitCode"]==0 and
             command.get("actualDriverTarget")=="wasm32-wasip1" and command.get("actualDriverSysroot")==sysroot and
             command.get("actualCompilerPath")==lex and ispin(command.get("actualCompilerCommandPin"),M),"sdk-config-target")
        row=match[0]["identity"];need(row["lexicalPath"]==lex and row["provider"]=="sdk34" and ispin(row["pin"],128*M),"sdk-config-tools")
        # Actual exact raw ledger endpoint from fixed named driver, not a
        # graph-derived path. SDK wrapper later performs full directory/tool
        # endpoint placement. This is a small current descriptor stat rejoin.
        e=reader.endpoint("bin/"+name);p=reader.entry(e["physicalRelative"])
        need(e["physicalRole"]=="sdk34" and e["physicalKind"] in ("file","hard") and
             p["pin"]==row["pin"] and e["actualResolvedStat9"]==row["stat9"] and
             row["canonicalPath"]==str(reader.root/e["physicalRelative"]) and
             reader.endpoint_rejoin(e) is True and reader.endpoint("bin/"+name)==e,"sdk-config-tools")
        if lang=="CXX":
            dirs=current["implicitIncludeDirectories"];cxx=row
    need(type(dirs) is list and 1<=len(dirs)<=32 and len(dirs)==len(set(dirs)) and
         all(type(x) is str and Path(x).is_absolute() and str(Path(x))==x and
             not any(y in (".","..") for y in Path(x).parts) and Path(x).is_relative_to(reader.root) and Path(x)!=reader.root for x in dirs),
         "sdk-config-dirs")
    need(config_rejoin(config_pin,config) is True and tool_rejoin(tools_pin,tools) is True,"sdk-config-current")
    out={"actualSameRunTargetCompilerMetadataVerified":True,"actualSdkArchivePin":list(wrapper.SDKPIN),
         "actualTargetTriple":"wasm32-wasip1","actualTargetPointerBytes":4,"actualCxxCompilerId":"Clang",
         "actualCxxCompilerPath":cxx["lexicalPath"],"actualCxxCompilerPin":cxx["pin"],"actualTargetSysroot":sysroot,
         "actualCxxImplicitIncludeDirectories":dirs,"actualTargetConfigReceiptPin":config_pin}
    return out,pin(canon(out))
