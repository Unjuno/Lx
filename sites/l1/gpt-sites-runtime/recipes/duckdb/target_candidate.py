#!/usr/bin/env python3
"""DuckDB 1.3.0 finite WASIp1 candidate groups: representative five, four Python binding roles, five binding residual roles, six secondary bindings, six native engine unity roles, three common/exception/function unity roles, four additional binding/PostgresParser stock roles, two cast/buffer native unity roles, one scalar-operator, one function-cast and one storage-statistics stock native unity role.
No download, source import, link, guest, runtime distribution or Site activation.
"""
import argparse, ctypes, hashlib, json, os, re, resource, shlex, signal, stat, subprocess, time
from pathlib import Path

HERE=Path(__file__).resolve().parent
LOCK_PIN=[236348,"38285d2a9e1ba991448a6ec7fed3ff4af6003c458c1414704530dbf0b8f83849"]
D=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
F=os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK
W=os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pin(b):return [len(b),hashlib.sha256(b).hexdigest()]
def git(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def stamp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def safe(n):
    need(isinstance(n,str) and n and not n.startswith("/") and "\\" not in n and "\0" not in n and all(x not in ("",".","..") for x in n.split("/")),"unsafe role path")
    return n
def read_named(p,expected=None,cap=96*1024*1024):
    p=Path(p).absolute();need(p.resolve(strict=True)==p,"canonical named input required")
    fd=os.open(p,F)
    try:
        s=os.fstat(fd);need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<=s.st_size<=cap and stamp(s)==stamp(p.lstat()),"bounded regular input required")
        buf=bytearray()
        while len(buf)<s.st_size:
            b=os.read(fd,min(1048576,s.st_size-len(buf)));need(b,"short input");buf.extend(b)
        need(os.read(fd,1)==b"" and stamp(s)==stamp(os.fstat(fd))==stamp(p.lstat()),"input changed")
        b=bytes(buf)
        if expected is not None:need(pin(b)==expected,"exact input hash mismatch")
        return b,stamp(s)
    finally:os.close(fd)
def load_lock():
    b,_=read_named(HERE/"target-candidate.lock.json",LOCK_PIN,300000)
    L=json.loads(b);need(L["schema"]=="lx.duckdb130.wasip1-compile-candidate/v10" and L["target"]=="wasm32-wasip1","exact target lock")
    paths=[x["path"] for x in L["bindingRoles"]];need(len(paths)==len(set(paths))==4 and set(paths).isdisjoint(x["path"] for x in L["roles"]),"distinct binding roles")
    need(len(L["bindingOwnerCandidates"])==8 and all(x["source"] in paths for x in L["bindingOwnerCandidates"]),"binding owner candidate scope")
    residual=[x["path"] for x in L["bindingResidualRoles"]]
    need(len(residual)==len(set(residual))==5 and set(residual).isdisjoint(paths+[x["path"] for x in L["roles"]]),"distinct binding residual roles")
    prior=L["bindingResidualOwnerCandidates"]
    need(len(prior)==17 and len({x["symbol"] for x in prior})==14 and len({(x["caller"],x["symbol"]) for x in prior})==17 and all(x["source"] in residual and type(x["priorCodeFunctionIndexRelocations"]) is int and x["priorCodeFunctionIndexRelocations"]>0 and len(x["wire"])==2 for x in prior),"binding residual owner scope")
    secondary=[x["path"] for x in L["bindingSecondaryRoles"]]
    need(len(secondary)==len(set(secondary))==6 and set(secondary).isdisjoint(paths+residual+[x["path"] for x in L["roles"]]),"distinct secondary binding roles")
    prior2=L["bindingSecondaryOwnerCandidates"]
    need(len(prior2)==14 and len({x["symbol"] for x in prior2})==14 and all(x["source"] in secondary and type(x["priorCodeFunctionIndexRelocations"]) is int and x["priorCodeFunctionIndexRelocations"]>0 and len(x["wire"])==2 for x in prior2),"binding secondary owner scope")
    engine=[x["path"] for x in L["engineUnityRoles"]]
    need(len(engine)==len(set(engine))==6 and set(engine).isdisjoint(paths+residual+secondary+[x["path"] for x in L["roles"]]),"distinct six published native unity roles")
    pe=L["engineUnityOwnerCandidates"]
    need(len(pe)==len({(x["caller"],x["symbol"]) for x in pe})==60 and len({x["symbol"] for x in pe})==34 and all(x["source"] in engine and type(x["priorCodeFunctionIndexRelocations"]) is int and x["priorCodeFunctionIndexRelocations"]>0 and len(x["wire"])==2 for x in pe),"engine unity owner candidate scope")
    ev=L["eraVariant"];need(ev["role"]=="duckdb_build/src/include/duckdb/common/enums/date_part_specifier.hpp" and len(ev["spans"])==2 and ev["inverseExact"] and ev["enumTokensUnchanged"],"exact ERA overlay scope")
    common=[x["path"] for x in L["commonUnityRoles"]]
    need(len(common)==len(set(common))==3 and set(common).isdisjoint(paths+residual+secondary+engine+[x["path"] for x in L["roles"]]),"distinct common unity roles")
    pc=L["commonUnityOwnerCandidates"]
    need(len(pc)==len({(x["caller"],x["symbol"]) for x in pc})==190 and len({x["symbol"] for x in pc})==49 and all(x["source"] in common and type(x["priorCodeFunctionIndexRelocations"]) is int and x["priorCodeFunctionIndexRelocations"]>0 and len(x["wire"])==2 for x in pc),"common unity owner scope")
    cv=L["commonVariant"];need(cv["wrapper"]==L["commonUnityRoles"][0] and [x["role"] for x in cv["rows"]]==["duckdb_build/src/common/printer.cpp","duckdb_build/src/common/enum_util.cpp"] and [len(x["spans"]) for x in cv["rows"]]==[1,2] and all(x["inverseExact"] for x in cv["rows"]),"exact common variant scope")
    post=[x["path"] for x in L["bindingPostgresRoles"]]
    need(len(post)==len(set(post))==4 and set(post).isdisjoint(paths+residual+secondary+engine+common+[x["path"] for x in L["roles"]]),"distinct three binding and one standalone PostgresParser role")
    need(post==["src/native/python_conversion.cpp","src/native/python_objects.cpp","src/numpy/raw_array_wrapper.cpp","duckdb_build/third_party/libpg_query/postgres_parser.cpp"],"exact four stock roles")
    pp=L["bindingPostgresOwnerCandidates"];extra=L["bindingPostgresAggregateOnly"]
    need(len(pp)==len({(x["caller"],x["symbol"]) for x in pp})==13 and len({x["symbol"] for x in pp})==12 and all(x["source"] in post and type(x["priorCodeFunctionIndexRelocations"]) is int and x["priorCodeFunctionIndexRelocations"]>0 and len(x["wire"])==2 for x in pp) and sum(x["priorCodeFunctionIndexRelocations"] for x in pp)==57,"exact finite owner candidate scope")
    need(len(extra)==1 and extra[0]["symbol"]=="_ZN6duckdb12PythonObject10InitializeEv" and extra[0]["wire"]==[[],[]] and extra[0]["source"]==post[1] and extra[0]["priorCodeFunctionIndexRelocations"]==1 and "caller" not in extra[0],"aggregate-only additional reference; no inferred caller")
    cb=[x["path"] for x in L["castBufferRoles"]]
    need(cb==["duckdb_build/ub_src_common_operator.cpp","duckdb_build/ub_src_storage_buffer.cpp"] and set(cb).isdisjoint(paths+residual+secondary+engine+common+post+[x["path"] for x in L["roles"]]),"distinct two stock cast/buffer unity roles")
    ca=L["castBufferAggregateCandidates"];cx=L["castBufferExcludedMultiply"]
    need(len(ca)==len({x["name"] for x in ca})==23 and all(x["candidateOwner"] in cb and x["priorState"]=="noDefinition" and len(x["wire"])==2 and type(x["priorRoleOccurrences"]) is int and x["priorRoleOccurrences"]>0 and type(x["priorCodeFunctionIndexRelocations"]) is int and x["priorCodeFunctionIndexRelocations"]>0 and "caller" not in x for x in ca) and sum(x["priorRoleOccurrences"] for x in ca)==50 and sum(x["priorCodeFunctionIndexRelocations"] for x in ca)==920,"exact aggregate-only owner scope")
    need(len(cx)==2 and len({x["name"] for x in cx})==2 and all("TryMultiplyOperator" in x["name"] and "caller" not in x for x in cx) and sum(x["priorCodeFunctionIndexRelocations"] for x in cx)==33 and all(x["currentTwoRoleDefined"] is False and x["currentTwoRoleUOwner"]==cb[0] for x in cx) and [x["currentTwoRoleCodeIndexRelocations"] for x in cx]==[30,4] and not {x["name"] for x in cx}&{x["name"] for x in ca},"separate excluded multiply declarations; no caller or provider claim")
    cr=L["castBufferSourceRoutes"]
    need(len(cr)==3 and all(x["wrapper"] in cb and x["implementation"]["path"]=="duckdb_build/"+safe(x["include"]) and type(x["line"]) is int and x["line"]>=1 for x in cr) and len({x["include"] for x in cr})==3,"exact stock include routes")
    so=[x["path"] for x in L["scalarOperatorRoles"]]
    need(so==["duckdb_build/ub_src_function_scalar_operator.cpp"] and set(so).isdisjoint(paths+residual+secondary+engine+common+post+cb+[x["path"] for x in L["roles"]]),"distinct one stock scalar-operator unity role")
    sr=L["scalarOperatorPriorRows"]
    need(len(sr)==len({(x["caller"],x["symbol"]) for x in sr})==6 and len({x["symbol"] for x in sr})==2 and all(x["source"]==so[0] and x["caller"] in paths+residual+secondary+engine+common+post+cb+[y["path"] for y in L["roles"]] and x["priorStatus"]=="noDefinition" and len(x["wire"])==2 and type(x["priorCodeFunctionIndexRelocations"]) is int and x["priorCodeFunctionIndexRelocations"]>0 for x in sr) and sum(x["priorCodeFunctionIndexRelocations"] for x in sr)==68,"exact six actual current35 caller rows and two target names")
    sc=L["scalarOperatorSourceRoute"];routes=L["scalarOperatorWrapperIncludes"]
    need(sc["wrapper"]==so[0] and sc["line"]==5 and sc["include"]=="src/function/scalar/operator/multiply.cpp" and sc["implementation"]["path"]=="duckdb_build/"+safe(sc["include"]) and sc["implementationNotSeparatelyListed"] is True,"exact stock multiply implementation route")
    need([x["line"] for x in routes]==[1,3,5,7] and [x["include"] for x in routes]==["src/function/scalar/operator/add.cpp","src/function/scalar/operator/arithmetic.cpp","src/function/scalar/operator/multiply.cpp","src/function/scalar/operator/subtract.cpp"] and all(x["wrapper"]==so[0] for x in routes),"exact four stock wrapper lexical routes")
    sm=L["scalarOperatorActualDirect"];sa=L["scalarOperatorAggregateCandidates"];se=L["scalarOperatorEvidence"]
    need(len(sm)==6 and all(x["actualStrongExact"] is True and x["actualDefinitionFlags"]==4 and type(x["actualCodeIndex"]) is int and x["actualCodeIndex"]>=0 and all(x[k]==y[k] for k in ("caller","symbol","wire","source","priorCodeFunctionIndexRelocations")) for x,y in zip(sm,sr)) and len({x["symbol"] for x in sm})==2,"exact measured direct code/wire identities")
    need(len(sa)==len({x["name"] for x in sa})==26 and all(x["classification"]=="single-strong-exact-candidate" and x["actualOwner"]==so[0] and x["actualDefinitionFlags"]==4 and x["priorStatus"]=="noDefinition" and type(x["actualCodeIndex"]) is int and x["actualCodeIndex"]>=0 and "caller" not in x for x in sa) and sum(x["priorRoleOccurrences"] for x in sa)==34 and sum(x["priorCodeFunctionIndexRelocations"] for x in sa)==181 and {x["symbol"] for x in sm}<={x["name"] for x in sa},"separate actual aggregate candidates include mandatory two; no additional caller claim")
    need(se["compileOnly"] and se["independentCurrentMachineVerified"] and se["aggregateIncludesMandatoryTwo"] and not any(se[k] for k in ("link","guest","site")),"compile-only evidence scope")
    fc=[x["path"] for x in L["functionCastRoles"]]
    need(fc==["duckdb_build/ub_src_function_cast.cpp"] and set(fc).isdisjoint(paths+residual+secondary+engine+common+post+cb+so+[x["path"] for x in L["roles"]]),"distinct stock function-cast unity role")
    fp=L["functionCastPriorRows"];fm=L["functionCastActualDirect"];fa=L["functionCastAggregateCandidates"];fe=L["functionCastEvidence"]
    need(len(fp)==len({(x["caller"],x["symbol"]) for x in fp})==3 and len({x["symbol"] for x in fp})==2 and all(x["source"]==fc[0] and x["caller"] in paths+residual+secondary+engine+common+post+cb+so+[y["path"] for y in L["roles"]] and x["priorStatus"]=="noDefinition" and len(x["wire"])==2 and type(x["priorCodeFunctionIndexRelocations"]) is int and x["priorCodeFunctionIndexRelocations"]>0 for x in fp) and sum(x["priorCodeFunctionIndexRelocations"] for x in fp)==105,"exact three measured caller rows and two target names")
    fr=L["functionCastSourceRoute"];fi=L["functionCastWrapperIncludes"]
    need(fr["wrapper"]==fc[0] and fr["line"]==11 and fr["include"]=="src/function/cast/default_casts.cpp" and fr["implementation"]["path"]=="duckdb_build/"+safe(fr["include"]) and fr["implementationNotSeparatelyListed"] is True,"exact stock default-cast implementation route")
    need(len(fi)==len({x["include"] for x in fi})==19 and [x["line"] for x in fi]==list(range(1,38,2)) and all(x["wrapper"]==fc[0] and safe(x["include"]).startswith("src/function/cast/") for x in fi) and fi[5]["include"]==fr["include"],"exact nineteen stock wrapper lexical routes")
    need(len(fm)==3 and all(x["actualStrongExact"] is True and x["actualDefinitionFlags"]==4 and type(x["actualCodeIndex"]) is int and x["actualCodeIndex"]>=0 and all(x[k]==y[k] for k in ("caller","symbol","wire","source","priorCodeFunctionIndexRelocations")) for x,y in zip(fm,fp)) and len({x["symbol"] for x in fm})==2,"exact measured direct code/wire identities")
    need(len(fa)==len({x["name"] for x in fa})==6 and all(x["classification"]=="single-strong-exact-candidate" and x["actualOwner"]==fc[0] and x["actualDefinitionFlags"]==4 and x["priorStatus"]=="noDefinition" and type(x["actualCodeIndex"]) is int and x["actualCodeIndex"]>=0 and "caller" not in x for x in fa) and sum(x["priorRoleOccurrences"] for x in fa)==8 and sum(x["priorCodeFunctionIndexRelocations"] for x in fa)==118 and {x["symbol"] for x in fm}<={x["name"] for x in fa},"separate actual aggregate includes mandatory two")
    need(fe["compileOnly"] and fe["independentCurrentMachineVerified"] and fe["aggregateIncludesMandatoryTwo"] and not any(fe[k] for k in ("link","guest","site")),"compile-only evidence scope")
    ss=[x["path"] for x in L["statisticsRoles"]]
    need(ss==["duckdb_build/ub_src_storage_statistics.cpp"] and set(ss).isdisjoint(paths+residual+secondary+engine+common+post+cb+so+fc+[x["path"] for x in L["roles"]]),"distinct stock storage-statistics unity role")
    sp=L["statisticsPriorRows"];sm=L["statisticsActualDirect"];sa=L["statisticsAggregateCandidates"];se=L["statisticsEvidence"]
    need(len(sp)==len({(x["caller"],x["symbol"]) for x in sp})==6 and len({x["symbol"] for x in sp})==6 and all(x["source"]==ss[0] and x["caller"]==so[0] and x["priorStatus"]=="noDefinition" and len(x["wire"])==2 and type(x["priorCodeFunctionIndexRelocations"]) is int and x["priorCodeFunctionIndexRelocations"]>0 for x in sp) and sum(x["priorCodeFunctionIndexRelocations"] for x in sp)==134,"exact six actual scalar operator caller rows")
    sr=L["statisticsSourceRoute"];si=L["statisticsWrapperIncludes"]
    need(sr["wrapper"]==ss[0] and sr["line"]==11 and sr["include"]=="src/storage/statistics/numeric_stats.cpp" and sr["implementation"]["path"]=="duckdb_build/"+safe(sr["include"]) and sr["implementationNotSeparatelyListed"] is True and [x["method"] for x in sr["targetDefinitionLines"]]==["Min","Max","HasMinMax","CreateEmpty","SetMax","SetMin"] and [x["line"] for x in sr["targetDefinitionLines"]]==[395,402,377,19,333,328],"exact stock NumericStats implementation route and six lexical coordinates")
    need(len(si)==len({x["include"] for x in si})==9 and [x["line"] for x in si]==list(range(1,18,2)) and all(x["wrapper"]==ss[0] and safe(x["include"]).startswith("src/storage/statistics/") for x in si) and si[5]["include"]==sr["include"],"exact nine stock wrapper lexical routes")
    need(len(sm)==6 and all(x["actualStrongExact"] is True and x["actualDefinitionFlags"]==4 and type(x["actualCodeIndex"]) is int and x["actualCodeIndex"]>=0 and all(x[k]==y[k] for k in ("caller","symbol","wire","source","priorCodeFunctionIndexRelocations")) for x,y in zip(sm,sp)) and len({x["symbol"] for x in sm})==6,"exact measured direct code/wire identities")
    need(len(sa)==len({x["name"] for x in sa})==10 and all(x["classification"]=="single-strong-exact-candidate" and x["actualOwner"]==ss[0] and x["actualDefinitionFlags"]==4 and x["priorStatus"]=="noDefinition" and type(x["actualCodeIndex"]) is int and x["actualCodeIndex"]>=0 and "caller" not in x for x in sa) and sum(x["priorRoleOccurrences"] for x in sa)==10 and sum(x["priorCodeFunctionIndexRelocations"] for x in sa)==162 and {x["symbol"] for x in sm}<={x["name"] for x in sa},"separate actual aggregate includes mandatory six")
    need(se["compileOnly"] and se["independentCurrentMachineVerified"] and se["aggregateIncludesMandatorySix"] and se["serializationLexicalHoldNames"]==2 and se["serializationLexicalHoldRefs"]==12 and not any(se[k] for k in ("link","guest","site")),"compile-only evidence scope and separate serialization HOLD")
    notice,_=read_named(HERE/L["license"]["name"],L["license"]["pin"],4096)
    need(git(notice)==L["license"]["git"],"original MIT notice mismatch")
    return L
def stage_receipt(stage,L):
    b,_=read_named(stage/"stage-receipt.json",L["sourceStageReceipt"],2*1024*1024)
    r=json.loads(b);need(r["GO"] and r["stage"]=="source-only" and not any(r[k] for k in ("native","link","guest","site")),"exact source-only stage")
    rows={safe(x["path"]):[x["bytes"],x["sha256"]] for x in r["files"]}
    need(len(rows)==len(r["files"])==L["sourceStageFiles"] and sum(x[0] for x in rows.values())==L["sourceStageBytes"],"exact stage roster")
    roles=r["roles"];need(roles["includeDirectories"]==L["includeDirs"] and len(roles["listedNativeSources"])==354 and len(roles["pythonBindingSources"])==37,"exact published stock roster")
    source_git={x["path"]:x["gitBlob"] for x in r["files"]}
    for row in L["roles"]+L["bindingRoles"]+L["bindingResidualRoles"]+L["bindingSecondaryRoles"]+L["engineUnityRoles"]+L["commonUnityRoles"]+L["bindingPostgresRoles"]+L["castBufferRoles"]+L["scalarOperatorRoles"]+L["functionCastRoles"]+L["statisticsRoles"]:need(rows[row["path"]]==row["pin"] and source_git[row["path"]]==row["git"] and row["path"] in roles["listedNativeSources"]+roles["pythonBindingSources"],"exact selected role")
    need(all(x["path"] in roles["pythonBindingSources"] for x in L["bindingPostgresRoles"][:3]) and L["bindingPostgresRoles"][3]["path"] in roles["listedNativeSources"],"exact binding and standalone stock roles")
    need(all(x["path"] in roles["listedNativeSources"] for x in L["castBufferRoles"]),"exact stock unity roster")
    for x in L["castBufferSourceRoutes"]:
        s=x["implementation"];need(rows[s["path"]]==s["pin"] and source_git[s["path"]]==s["git"],"exact included stock implementation metadata")
    so=L["scalarOperatorRoles"][0]["path"];sc=L["scalarOperatorSourceRoute"]["implementation"];need(so in roles["listedNativeSources"] and sc["path"] not in roles["listedNativeSources"] and rows[sc["path"]]==sc["pin"] and source_git[sc["path"]]==sc["git"],"exact genuine listed wrapper and included implementation metadata")
    need(all("duckdb_build/"+safe(x["include"]) in rows for x in L["scalarOperatorWrapperIncludes"]),"all exact stock wrapper route names in source stage")
    fc=L["functionCastRoles"][0]["path"];fr=L["functionCastSourceRoute"]["implementation"];need(fc in roles["listedNativeSources"] and fr["path"] not in roles["listedNativeSources"] and rows[fr["path"]]==fr["pin"] and source_git[fr["path"]]==fr["git"],"exact genuine function-cast wrapper and included implementation metadata")
    need(all("duckdb_build/"+safe(x["include"]) in rows for x in L["functionCastWrapperIncludes"]),"all exact function-cast wrapper route names in source stage")
    ss=L["statisticsRoles"][0]["path"];sr=L["statisticsSourceRoute"]["implementation"];need(ss in roles["listedNativeSources"] and sr["path"] not in roles["listedNativeSources"] and rows[sr["path"]]==sr["pin"] and source_git[sr["path"]]==sr["git"],"exact genuine storage statistics wrapper and included implementation metadata")
    need(all("duckdb_build/"+safe(x["include"]) in rows for x in L["statisticsWrapperIncludes"]),"all exact storage statistics wrapper route names in source stage")
    h=L["castBufferMultiplyHeader"];need(rows[h["path"]]==h["pin"] and source_git[h["path"]]==h["git"],"exact declaration-only header metadata")
    need(rows[L["eraVariant"]["role"]]==L["eraVariant"]["oldPin"] and source_git[L["eraVariant"]["role"]]==L["eraVariant"]["oldGit"],"exact stock ERA header in stage")
    for spec in L["commonVariant"]["rows"]:need(rows[spec["role"]]==spec["oldPin"] and source_git[spec["role"]]==spec["oldGit"],"exact stock common source in stage")
    return rows
def corrected_scheduler(stock,spec):
    need(pin(stock)==spec["oldPin"] and git(stock)==spec["oldGit"],"exact stock scheduler source")
    span=spec["span"];lo=span["offset"];old=span["old"].encode();new=span["new"].encode()
    need(pin(old)==span["oldPin"] and pin(new)==span["newPin"] and stock.count(old)==1 and stock[lo:lo+len(old)]==old,"exact single stock guard")
    result=stock[:lo]+new+stock[lo+len(old):]
    need(pin(result)==spec["newPin"] and git(result)==spec["newGit"] and result[:lo]+old+result[lo+len(new):]==stock,"exact reversible scheduler guard")
    return result
def corrected_era(stock,spec):
    need(pin(stock)==spec["oldPin"] and git(stock)==spec["oldGit"],"exact stock ERA header")
    result=bytearray();at=0
    for lo,hi,ins in spec["spans"]:
        need(type(lo) is int and lo==hi and at<=lo<=len(stock),"exact insertion span")
        result+=stock[at:lo]+ins.encode();at=hi
    result+=stock[at:];result=bytes(result)
    inv=result
    for lo,hi,ins in reversed(spec["spans"]):
        raw=ins.encode();off=lo+sum(len(z.encode()) for a,b,z in spec["spans"] if a<lo)
        need(inv[off:off+len(raw)]==raw,"exact inverse ERA insertion");inv=inv[:off]+inv[off+len(raw):]
    need(inv==stock and pin(result)==spec["newPin"] and git(result)==spec["newGit"] and stock.count(b"\tERA,\n")==result.count(b"\tERA,\n")==1,"reversible enum tokens")
    return result
def corrected_common(stock,spec):
    need(pin(stock)==spec["oldPin"] and git(stock)==spec["oldGit"],"exact stock common source")
    result=bytearray();at=0;insertions=[]
    for lo,hi,ins in spec["spans"]:
        need(type(lo) is int and type(hi) is int and lo==hi and at<=lo<=len(stock) and (not insertions or lo>insertions[-1][0]),"unique ordered insertion spans")
        raw=ins.encode();result+=stock[at:lo];insertions.append((lo,len(result),raw));result+=raw;at=hi
    result=bytes(result+stock[at:]);inv=result
    for _,off,raw in reversed(insertions):
        need(inv[off:off+len(raw)]==raw,"exact common inverse");inv=inv[:off]+inv[off+len(raw):]
    need(inv==stock and pin(result)==spec["newPin"] and git(result)==spec["newGit"],"exact reversible common variant")
    return result
def common_overlay_rows(L):
    c=L["commonVariant"]
    return [(c["wrapper"]["path"],c["wrapper"]["pin"])]+[(x["role"],x["newPin"]) for x in c["rows"]]+[(L["eraVariant"]["role"],L["eraVariant"]["newPin"])]
def overlay_common(stage,out,L):
    stage_receipt(stage,L);c=L["commonVariant"];u=c["wrapper"]
    ub,_=read_named(stage/u["path"],u["pin"],10000)
    need(git(ub)==u["git"] and all(ub.count(('#include "src/common/'+n+'.cpp"').encode())==1 for n in ("printer","enum_util")),"exact stock common umbrella")
    result={u["path"]:ub}
    for spec in c["rows"]:
        old,_=read_named(stage/safe(spec["role"]),spec["oldPin"],500000);result[spec["role"]]=corrected_common(old,spec)
    e=L["eraVariant"];old,_=read_named(stage/safe(e["role"]),e["oldPin"],10000);result[e["role"]]=corrected_era(old,e)
    fd=new_root(out)
    try:
        r={"GO":True,"stage":"source-only","files":{n:put(fd,n,b) for n,b in result.items()},"native":False,"link":False,"guest":False,"site":False}
        put(fd,"receipt.json",json.dumps(r,sort_keys=True,separators=(",",":")).encode()+b"\n");return r
    finally:os.close(fd)
def new_root(p):
    p=Path(p).absolute();need(p.parent.resolve(strict=True)==p.parent and not os.path.lexists(p),"fresh canonical output required")
    pd=os.open(p.parent,D)
    try:
        s=os.fstat(pd);need(stamp(s)[:5]==stamp(p.parent.lstat())[:5],"output parent identity")
        os.mkdir(p.name,0o700,dir_fd=pd);fd=os.open(p.name,D,dir_fd=pd)
        need(stamp(os.fstat(fd))==stamp(p.lstat()),"output root identity")
        return fd
    finally:os.close(pd)
def put(fd,name,b):
    parts=safe(name).split("/");d=os.dup(fd)
    try:
        for n in parts[:-1]:
            try:os.mkdir(n,0o700,dir_fd=d)
            except FileExistsError:pass
            q=os.open(n,D,dir_fd=d);os.close(d);d=q
        f=os.open(parts[-1],W,0o600,dir_fd=d)
        try:
            v=memoryview(b)
            while v:
                n=os.write(f,v);need(n>0,"write");v=v[n:]
            os.fsync(f);s=os.fstat(f)
            need(os.pread(f,len(b)+1,0)==b and stamp(s)==stamp(os.stat(parts[-1],dir_fd=d,follow_symlinks=False)),"exact output")
        finally:os.close(f)
        return pin(b)
    finally:os.close(d)
def overlay(stage,out,L):
    rows=stage_receipt(stage,L);u=L["umbrella"];s=L["scheduler"]
    ub,_=read_named(stage/u["path"],u["pin"],10000)
    need(git(ub)==u["git"] and ub.count(b'#include "src/parallel/task_scheduler.cpp"')==1,"exact stock umbrella")
    stock,_=read_named(stage/s["path"],s["oldPin"],100000)
    b=corrected_scheduler(stock,s)
    fd=new_root(out)
    try:
        result={"GO":True,"stage":"source-only","umbrella":put(fd,u["path"],ub),"scheduler":put(fd,s["path"],b),"native":False,"guest":False,"link":False}
        put(fd,"receipt.json",json.dumps(result,sort_keys=True,separators=(",",":")).encode()+b"\n")
        return result
    finally:os.close(fd)
def overlay_era(stage,out,L):
    stage_receipt(stage,L);s=L["eraVariant"];stock,_=read_named(stage/safe(s["role"]),s["oldPin"],10000)
    b=corrected_era(stock,s);fd=new_root(out)
    try:
        result={"GO":True,"stage":"source-only","header":put(fd,s["role"],b),"native":False,"guest":False,"link":False}
        put(fd,"receipt.json",json.dumps(result,sort_keys=True,separators=(",",":")).encode()+b"\n")
        return result
    finally:os.close(fd)
def plan(L):
    return {"GO":True,"stage":"compile-plan-only","target":L["target"],"roles":[x["path"] for x in L["roles"]],"flags":L["flags"],
            "includeDirectories":L["includeDirs"],"schedulerVariant":L["scheduler"]["span"],"sdkScope":L["sdk"]["scope"],"native":False,"link":False,"guest":False}
def plan_bindings(L):
    return {"GO":True,"stage":"binding-compile-plan-only","target":L["target"],"roles":[x["path"] for x in L["bindingRoles"]],"sourcePins":L["bindingRoles"],"flags":L["flags"],"includeDirectories":L["includeDirs"],"priorMeasuredReferences":L["bindingOwnerCandidates"],"sdkScope":L["sdk"]["scope"],"native":False,"link":False,"guest":False,"site":False}
def tool_policy():
    for k,v in ((resource.RLIMIT_AS,4294967296),(resource.RLIMIT_CPU,180),(resource.RLIMIT_FSIZE,134217728),(resource.RLIMIT_CORE,0)):
        lo,hi=resource.getrlimit(k);n=min([v]+[x for x in (lo,hi) if x!=resource.RLIM_INFINITY]);resource.setrlimit(k,(n,n))
    need(os.uname().machine=="x86_64" and os.uname().sysname=="Linux","offline compiler host Linux x86_64 required")
    class Filter(ctypes.Structure):_fields_=[("code",ctypes.c_ushort),("jt",ctypes.c_ubyte),("jf",ctypes.c_ubyte),("k",ctypes.c_uint32)]
    class Prog(ctypes.Structure):_fields_=[("len",ctypes.c_ushort),("filter",ctypes.POINTER(Filter))]
    b=[Filter(0x20,0,0,4),Filter(0x15,1,0,0xc000003e),Filter(0x06,0,0,0x80000000),Filter(0x20,0,0,0),Filter(0x35,0,1,0x40000000),Filter(0x06,0,0,0x50001)]
    for n in (41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,288,299,307,425):b.extend([Filter(0x15,0,1,n),Filter(0x06,0,0,0x50001)])
    b.append(Filter(0x06,0,0,0x7fff0000));arr=(Filter*len(b))(*b);p=Prog(len(b),arr);libc=ctypes.CDLL(None,use_errno=True)
    need(libc.prctl(38,1,0,0,0)==0 and libc.prctl(22,2,ctypes.byref(p),0,0)==0 and libc.prctl(21,0,0,0,0)==2,"compiler child network-denial failed")
def run_child(argv,fd,label,cwd,env,wall):
    blocked={signal.SIGINT,signal.SIGTERM};mask=signal.pthread_sigmask(signal.SIG_BLOCK,blocked);p=None;owned=False;cleaned=False;restored=False
    logs=[]
    def prep():signal.pthread_sigmask(signal.SIG_SETMASK,set());tool_policy()
    try:
        for suffix in (".stdout",".stderr"):logs.append(os.open(label+suffix,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd))
        p=subprocess.Popen(argv,cwd=cwd,env=env,stdin=subprocess.DEVNULL,stdout=logs[0],stderr=logs[1],start_new_session=True,preexec_fn=prep,close_fds=True)
        owned=os.getpgid(p.pid)==p.pid and os.getsid(p.pid)==p.pid;need(owned,"owned compiler process group")
        restored=True;signal.pthread_sigmask(signal.SIG_SETMASK,mask);deadline=time.monotonic()+wall
        while os.waitid(os.P_PID,p.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT) is None:
            if time.monotonic()>=deadline:break
            time.sleep(.05)
        timed=os.waitid(os.P_PID,p.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT) is None
    finally:
        signal.pthread_sigmask(signal.SIG_BLOCK,blocked)
        try:
            if p is not None and not cleaned:
                need(owned and os.getpgid(p.pid)==p.pid and os.getsid(p.pid)==p.pid,"owned group before cleanup")
                cleaned=True
                try:os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                p.wait(timeout=10)
            for f in logs:os.fsync(f);os.close(f)
        finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
    return {"child":p.returncode,"timed":timed}
def plan_binding_residuals(L):
    return {"GO":True,"stage":"binding-residual-plan-only","target":L["target"],"roles":[x["path"] for x in L["bindingResidualRoles"]],"sourcePins":L["bindingResidualRoles"],"flags":L["flags"],"includeDirectories":L["includeDirs"],"priorMeasuredCodeFunctionIndexReferences":L["bindingResidualOwnerCandidates"],"sdkScope":L["sdk"]["scope"],"native":False,"link":False,"guest":False,"site":False}
def plan_binding_secondary(L):
    return {"GO":True,"stage":"binding-secondary-plan-only","target":L["target"],"roles":[x["path"] for x in L["bindingSecondaryRoles"]],"sourcePins":L["bindingSecondaryRoles"],"flags":L["flags"],"includeDirectories":L["includeDirs"],"priorMeasuredCodeFunctionIndexReferences":L["bindingSecondaryOwnerCandidates"],"sdkScope":L["sdk"]["scope"],"native":False,"link":False,"guest":False,"site":False}
def plan_engine_unity(L):
    return {"GO":True,"stage":"engine-unity-plan-only","target":L["target"],"roles":[x["path"] for x in L["engineUnityRoles"]],"sourcePins":L["engineUnityRoles"],"flags":L["flags"],"includeDirectories":L["includeDirs"],"priorMeasuredCodeFunctionIndexReferences":L["engineUnityOwnerCandidates"],"eraVariant":L["eraVariant"],"preprocessBeforeCorrectedRole":True,"sdkScope":L["sdk"]["scope"],"native":False,"link":False,"guest":False,"site":False}
def plan_common_unity(L):
    return {"GO":True,"stage":"common-unity-plan-only","target":L["target"],"roles":[x["path"] for x in L["commonUnityRoles"]],"sourcePins":L["commonUnityRoles"],"flags":L["flags"],"includeDirectories":L["includeDirs"],"priorMeasuredCodeFunctionIndexReferences":L["commonUnityOwnerCandidates"],"commonVariant":L["commonVariant"],"eraVariant":L["eraVariant"],"preprocessBeforeCorrectedRole":True,"stockIncludeFallback":"duckdb_build","sdkScope":L["sdk"]["scope"],"native":False,"link":False,"guest":False,"site":False}
def plan_binding_postgres(L):
    return {"GO":True,"stage":"binding-postgres-plan-only","target":L["target"],"roles":[x["path"] for x in L["bindingPostgresRoles"]],"sourcePins":L["bindingPostgresRoles"],"flags":L["flags"],"includeDirectories":L["includeDirs"],"priorMeasuredCodeFunctionIndexReferences":L["bindingPostgresOwnerCandidates"],"priorAggregateOnly":L["bindingPostgresAggregateOnly"],"sdkScope":L["sdk"]["scope"],"native":False,"link":False,"guest":False,"site":False}
def plan_cast_buffer(L):
    return {"GO":True,"stage":"cast-buffer-plan-only","target":L["target"],"roles":[x["path"] for x in L["castBufferRoles"]],"sourcePins":L["castBufferRoles"],"stockSourceRoutes":L["castBufferSourceRoutes"],"flags":L["flags"],"includeDirectories":L["includeDirs"],"priorMeasuredAggregateCodeFunctionIndexReferences":L["castBufferAggregateCandidates"],"excludedMultiply":L["castBufferExcludedMultiply"],"sdkScope":L["sdk"]["scope"],"native":False,"link":False,"guest":False,"site":False}
def plan_scalar_operator(L):
    return {"GO":True,"stage":"scalar-operator-plan-only","target":L["target"],"roles":[x["path"] for x in L["scalarOperatorRoles"]],"sourcePins":L["scalarOperatorRoles"],"stockSourceRoute":L["scalarOperatorSourceRoute"],"wrapperIncludes":L["scalarOperatorWrapperIncludes"],"flags":L["flags"],"includeDirectories":L["includeDirs"],"priorMeasuredCodeFunctionIndexReferences":L["scalarOperatorPriorRows"],"actualDirectProviderEvidence":L["scalarOperatorActualDirect"],"separateAggregateCandidateEvidence":L["scalarOperatorAggregateCandidates"],"machineEvidence":L["scalarOperatorEvidence"],"sdkScope":L["sdk"]["scope"],"native":False,"link":False,"guest":False,"site":False}
def plan_function_cast(L):
    return {"GO":True,"stage":"function-cast-plan-only","target":L["target"],"roles":[x["path"] for x in L["functionCastRoles"]],"sourcePins":L["functionCastRoles"],"stockSourceRoute":L["functionCastSourceRoute"],"wrapperIncludes":L["functionCastWrapperIncludes"],"flags":L["flags"],"includeDirectories":L["includeDirs"],"priorMeasuredCodeFunctionIndexReferences":L["functionCastPriorRows"],"actualDirectProviderEvidence":L["functionCastActualDirect"],"separateAggregateCandidateEvidence":L["functionCastAggregateCandidates"],"machineEvidence":L["functionCastEvidence"],"sdkScope":L["sdk"]["scope"],"native":False,"link":False,"guest":False,"site":False}
def plan_storage_statistics(L):
    return {"GO":True,"stage":"storage-statistics-plan-only","target":L["target"],"roles":[x["path"] for x in L["statisticsRoles"]],"sourcePins":L["statisticsRoles"],"stockSourceRoute":L["statisticsSourceRoute"],"wrapperIncludes":L["statisticsWrapperIncludes"],"flags":L["flags"],"includeDirectories":L["includeDirs"],"priorMeasuredCodeFunctionIndexReferences":L["statisticsPriorRows"],"actualDirectProviderEvidence":L["statisticsActualDirect"],"separateAggregateCandidateEvidence":L["statisticsAggregateCandidates"],"machineEvidence":L["statisticsEvidence"],"sdkScope":L["sdk"]["scope"],"native":False,"link":False,"guest":False,"site":False}
def check_storage_statistics_dependencies(paths,stage,L):
    need(all(str(stage/("duckdb_build/"+safe(x["include"]))) in paths for x in L["statisticsWrapperIncludes"]),"actual nine stock wrapper implementation dependencies")
def check_function_cast_dependencies(paths,stage,L):
    need(all(str(stage/("duckdb_build/"+safe(x["include"]))) in paths for x in L["functionCastWrapperIncludes"]),"actual nineteen stock wrapper implementation dependencies")
def check_scalar_operator_dependencies(paths,stage,L):
    need(all(str(stage/("duckdb_build/"+safe(x["include"]))) in paths for x in L["scalarOperatorWrapperIncludes"]),"actual four stock wrapper implementation dependencies")
def check_cast_buffer_include(raw,route):
    line=route["line"];lines=raw.splitlines();expected=('#include "'+safe(route["include"])+'"').encode()
    need(1<=line<=len(lines) and lines[line-1]==expected and lines.count(expected)==1,"exact unique stock unity include route")
def common_lexical(b,variant,sdk,L):
    current="";enum_era=qualified=fmt=isatty=ioctl=macro=undef_header=undef_enum=0
    header=str(variant/L["eraVariant"]["role"]);printer=str(variant/L["commonVariant"]["rows"][0]["role"]);enum=str(variant/L["commonVariant"]["rows"][1]["role"])
    qualified_tokens=re.findall(rb"\bDatePartSpecifier\s*::\s*(?:ERA|0[xX]2002[cC]|131116)\b",b)
    for line in b.splitlines():
        m=re.fullmatch(rb'# (\d+) "([^"]+)"(?: [0-9 ]+)?',line)
        if m:current=m[2].decode("utf8","replace");continue
        if current==header:
            enum_era+=bool(re.fullmatch(rb"\s*ERA\s*,\s*",line));undef_header+=line==b"#undef ERA"
        if current==enum:
            qualified+=len(re.findall(rb"\bDatePartSpecifier\s*::\s*ERA\b",line));undef_enum+=line==b"#undef ERA"
        if current==printer:
            fmt+=bool(re.fullmatch(rb"\s*return\s+80\s*;\s*",line));isatty+=len(re.findall(rb"\bisatty\s*\(",line))
            ioctl+=len(re.findall(rb"\b(?:winsize|TIOCGWINSZ|ioctl)\b",line))
        if current==str(sdk/"share/wasi-sysroot/include/wasm32-wasip1/langinfo.h") and line==b"#define ERA 0x2002C":macro+=1
    decl=len(re.findall(rb"\benum class DatePartSpecifier\s*:\s*uint8_t\s*\{",b))
    return {"GO":decl==enum_era==qualified==len(qualified_tokens)==fmt==isatty==macro==undef_header==undef_enum==1 and ioctl==0,"enumDeclarations":decl,"enumERALiterals":enum_era,"qualifiedLiteralERA":qualified,"qualifiedERAorNumericExpansion":len(qualified_tokens),"printerFormatting80":fmt,"printerIsatty":isatty,"printerActiveIoctl":ioctl,"sdkERAMacro":macro,"headerUndef":undef_header,"enumUndef":undef_enum,"preprocessedPin":pin(b)}
def check_common_dependencies(paths,stage,variant,L):
    need(all(str(variant/n) in paths and str(stage/n) not in paths for n,_ in common_overlay_rows(L)),"actual four common overlay dependencies selected; stock counterparts excluded")
def era_lexical(b,overlay_path,sdk):
    current="";enum_era=0;sdk_macro=0;qualified=re.findall(rb"\bDatePartSpecifier\s*::\s*(?:ERA|0[xX]2002[cC]|131116)\b",b)
    for line in b.splitlines():
        m=re.fullmatch(rb'# (\d+) "([^"]+)"(?: [0-9 ]+)?',line)
        if m:current=m[2].decode("utf8","replace");continue
        if current==str(overlay_path) and re.fullmatch(rb"\s*ERA\s*,\s*",line):enum_era+=1
        if current==str(sdk/"share/wasi-sysroot/include/wasm32-wasip1/langinfo.h") and line==b"#define ERA 0x2002C":sdk_macro+=1
    decl=len(re.findall(rb"\benum class DatePartSpecifier\s*:\s*uint8_t\s*\{",b))
    return {"GO":decl==enum_era==sdk_macro==1 and len(qualified)==0,"enumDeclarations":decl,"enumERALiterals":enum_era,"sdkERAMacro":sdk_macro,"qualifiedERAorNumericExpansion":len(qualified),"preprocessedPin":pin(b)}
def era_preprocess(arg,source,sdk,stage,variant,out,fd,env,L,inputs,common=False):
    label="common-preprocess" if common else "era-preprocess";dep=out/(label+".d");target=out/"era-preprocess.ii"
    prefix=arg[:arg.index("-o")];argv=[*prefix,"-E","-dD","-o","-","-MD","-MF",str(dep),"-MT",str(target),str(source)]
    run=run_child(argv,fd,label,str(out/"work"),env,90);need(run["child"]==0 and not run["timed"],"actual ERA preprocessing child hold")
    raw,w=read_named(out/(label+".stdout"),cap=64*1024*1024);res=common_lexical(raw,variant,sdk,L) if common else era_lexical(raw,variant/L["eraVariant"]["role"],sdk)
    db,_=read_named(dep,cap=8*1024*1024);before,sep,rest=db.decode().replace("\\\n"," ").partition(":")
    need(sep and Path(before.strip()).resolve()==target,"actual preprocessor dependency target")
    paths=[str((out/"work"/p).resolve(strict=True)) for p in shlex.split(rest)]
    need(str(source) in paths and len(paths)==len(set(paths)) and str(variant/L["eraVariant"]["role"]) in paths and str(stage/L["eraVariant"]["role"]) not in paths,"actual ERA overlay preprocessor dependency")
    if common:check_common_dependencies(paths,stage,variant,L)
    for p in paths:
        if p in inputs:need(stamp(os.lstat(p))==inputs[p][2],"preprocessor input changed")
        else:need(Path(p).is_relative_to(sdk/"share/wasi-sysroot/include") or Path(p).is_relative_to(sdk/"lib/clang/23/include"),"foreign preprocessor dependency")
    need(stamp(os.stat(label+".stdout",dir_fd=fd,follow_symlinks=False))==w,"exact temporary preprocessing output");os.unlink(label+".stdout",dir_fd=fd)
    res.update({"dependencyCount":len(paths),"preprocessedTemporaryRemoved":True,"child":run["child"]});return res
def compile_roles(stage,sdk,cp,pybind,out,L,bindings=False,residuals=False,secondary=False,engine=False,common=False,binding_postgres=False,cast_buffer=False,scalar_operator=False,function_cast=False,storage_statistics=False):
    need(sum(bool(x) for x in (bindings,residuals,secondary,engine,common,binding_postgres,cast_buffer,scalar_operator,function_cast,storage_statistics))<=1,"select one candidate group")
    need(os.uname().machine=="x86_64" and os.uname().sysname=="Linux","candidate compiler host Linux x86_64")
    rows=stage_receipt(stage,L);inputs={};selected=L["statisticsRoles"] if storage_statistics else L["functionCastRoles"] if function_cast else L["scalarOperatorRoles"] if scalar_operator else L["castBufferRoles"] if cast_buffer else L["bindingPostgresRoles"] if binding_postgres else L["commonUnityRoles"] if common else L["engineUnityRoles"] if engine else L["bindingSecondaryRoles"] if secondary else L["bindingResidualRoles"] if residuals else L["bindingRoles"] if bindings else L["roles"]
    binding_group=bindings or residuals or secondary or binding_postgres or cast_buffer or scalar_operator or function_cast or storage_statistics
    selected_git={r["path"]:r["git"] for r in selected}
    if cast_buffer:
        selected_git.update({x["implementation"]["path"]:x["implementation"]["git"] for x in L["castBufferSourceRoutes"]})
    if scalar_operator:
        selected_git[L["scalarOperatorSourceRoute"]["implementation"]["path"]]=L["scalarOperatorSourceRoute"]["implementation"]["git"]
    if function_cast:
        selected_git[L["functionCastSourceRoute"]["implementation"]["path"]]=L["functionCastSourceRoute"]["implementation"]["git"]
    if storage_statistics:
        selected_git[L["statisticsSourceRoute"]["implementation"]["path"]]=L["statisticsSourceRoute"]["implementation"]["git"]
    for n,p in rows.items():
        b,w=read_named(stage/n,p)
        if n in selected_git:need(git(b)==selected_git[n],"exact selected stock source Git")
        if cast_buffer:
            for route in L["castBufferSourceRoutes"]:
                if n==route["wrapper"]:check_cast_buffer_include(b,route)
        if scalar_operator:
            for route in L["scalarOperatorWrapperIncludes"]:
                if n==route["wrapper"]:check_cast_buffer_include(b,route)
        if function_cast:
            for route in L["functionCastWrapperIncludes"]:
                if n==route["wrapper"]:check_cast_buffer_include(b,route)
        if storage_statistics:
            for route in L["statisticsWrapperIncludes"]:
                if n==route["wrapper"]:check_cast_buffer_include(b,route)
        inputs[str(stage/n)]=("duckdb-source",n,w,p)
    for n,p in L["cpython"]["files"]:
        _,w=read_named(cp/safe(n),p,2000000);inputs[str(cp/n)]=("CPython-target-header",n,w,p)
    for n,p,g in L["pybind11"]["files"]:
        b,w=read_named(pybind/safe(n),p,2000000);need(git(b)==g,"exact pybind candidate header");inputs[str(pybind/n)]=("pybind11-candidate-header",n,w,p)
    for n,p in L["sdk"]["anchors"]:read_named(sdk/safe(n),p,10000000)
    clang=(sdk/"bin/clang++").resolve(strict=True);need(clang.is_relative_to(sdk) and clang.is_file(),"explicit SDK clang++ required")
    fd=new_root(out);reports=[];oldmask=os.umask(0o077)
    previous={s:signal.getsignal(s) for s in (signal.SIGTERM,signal.SIGINT)}
    def sig(n,f):raise InterruptedError("outer signal")
    for s in previous:signal.signal(s,sig)
    try:
        for n in ("work","tmp"):os.mkdir(n,0o700,dir_fd=fd)
        variant=out/"overlay"
        if common:
            overlay_common(stage,variant,L)
            for n,p in common_overlay_rows(L):
                _,w=read_named(variant/n,p,500000);inputs[str(variant/n)]=("common-variant",n,w,p)
        elif engine:
            overlay_era(stage,variant,L)
            n=L["eraVariant"]["role"];p=L["eraVariant"]["newPin"];_,w=read_named(variant/n,p,10000);inputs[str(variant/n)]=("ERA-variant",n,w,p)
        elif not binding_group:
            overlay(stage,variant,L)
            for n,p in ((L["umbrella"]["path"],L["umbrella"]["pin"]),(L["scheduler"]["path"],L["scheduler"]["newPin"])):
                _,w=read_named(variant/n,p,100000);inputs[str(variant/n)]=("scheduler-variant",n,w,p)
        env={"PATH":"/usr/bin:/bin","LANG":"C","LC_ALL":"C","TZ":"UTC","HOME":str(out),"TMPDIR":str(out/"tmp")}
        ver=run_child([str(sdk/"bin/clang++"),"--version"],fd,"compiler-version",str(out/"work"),env,10)
        vb,_=read_named(out/"compiler-version.stdout",cap=65536)
        need(ver["child"]==0 and not ver["timed"] and b"clang version" in vb and b"23.1.0-wasi-sdk" in vb,"actual compiler candidate version mismatch")
        for role in selected:
            n=role["path"];common_role=common and n==L["commonVariant"]["wrapper"]["path"];source=(variant if common_role or (not binding_group and not engine and not common and n==L["umbrella"]["path"]) else stage)/n;label=n.replace("/","__")+".obj";target=out/label;dep=out/(label+".d")
            era_role=engine and n==L["engineUnityEvidence"]["priorFailedRole"]
            extra=["-I"+str(variant/"duckdb_build/src/include")] if common_role or era_role else []
            fallback=["-I"+str(stage/"duckdb_build")] if common_role else []
            arg=[str(sdk/"bin/clang++"),"--target=wasm32-wasip1","--sysroot="+str(sdk/"share/wasi-sysroot"),*L["flags"],*extra,*["-I"+str(stage/p) for p in L["includeDirs"]],*fallback,"-I"+str(cp),"-I"+str(pybind/"include"),"-o",str(target),"-c",str(source),"-MD","-MF",str(dep),"-MT",str(target)]
            item={"role":n,"GO":False}
            try:
                if era_role or common_role:
                    item["preprocess"]=era_preprocess(arg,source,sdk,stage,variant,out,fd,env,L,inputs,common=common_role);need(item["preprocess"]["GO"],"actual scoped overlay lexical hold")
                item.update(run_child(arg,fd,label,str(out/"work"),env,200))
                if item["child"]==0 and not item["timed"]:
                    ob,_=read_named(target,cap=128*1024*1024);need(ob[:8]==b"\0asm\1\0\0\0","actual relocatable Wasm output framing")
                    db,_=read_named(dep,cap=8*1024*1024)
                    before,sep,rest=db.decode().replace("\\\n"," ").partition(":");need(sep and Path(before.strip()).resolve()==target,"actual dependency target")
                    paths=[str((out/"work"/p).resolve(strict=True)) for p in shlex.split(rest)];need(str(source) in paths and len(paths)==len(set(paths)),"exact current unique dependencies")
                    if scalar_operator:check_scalar_operator_dependencies(paths,stage,L)
                    if function_cast:check_function_cast_dependencies(paths,stage,L)
                    if storage_statistics:check_storage_statistics_dependencies(paths,stage,L)
                    dr=[]
                    for p in paths:
                        if p in inputs:
                            kind,rel,w,pin0=inputs[p];need(stamp(os.lstat(p))==w,"input changed since verification")
                        else:
                            path=Path(p);need(path.is_relative_to(sdk/"share/wasi-sysroot/include") or path.is_relative_to(sdk/"lib/clang/23/include"),"foreign dependency")
                            raw,w=read_named(path,cap=16*1024*1024);kind="SDK-observed-not-pre-pinned";rel=str(path.relative_to(sdk));pin0=pin(raw)
                        dr.append([kind,rel,pin0])
                    if era_role:need(str(variant/L["eraVariant"]["role"]) in paths and str(stage/L["eraVariant"]["role"]) not in paths,"actual ERA variant selected")
                    if common_role:check_common_dependencies(paths,stage,variant,L)
                    elif source.is_relative_to(variant):
                        need(str(variant/L["scheduler"]["path"]) in paths and str(stage/L["scheduler"]["path"]) not in paths,"actual scheduler variant selected")
                    item.update({"GO":True,"object":pin(ob),"dependencyCount":len(dr),"dependencies":dr})
            except (OSError,ValueError,subprocess.SubprocessError) as exc:item["error"]=type(exc).__name__
            reports.append(item)
        result={"GO":len(reports)==len(selected) and all(r["GO"] for r in reports),"stage":"storage-statistics-candidate-compile-only" if storage_statistics else "function-cast-candidate-compile-only" if function_cast else "scalar-operator-candidate-compile-only" if scalar_operator else "cast-buffer-candidate-compile-only" if cast_buffer else "binding-postgres-candidate-compile-only" if binding_postgres else "common-unity-candidate-compile-only" if common else "engine-unity-candidate-compile-only" if engine else "binding-secondary-candidate-compile-only" if secondary else "binding-residual-candidate-compile-only" if residuals else "binding-candidate-compile-only" if bindings else "candidate-compile-only","roles":reports,"sdkScope":L["sdk"]["scope"],"link":False,"guest":False,"site":False}
        put(fd,"receipt.json",json.dumps(result,sort_keys=True,separators=(",",":")).encode()+b"\n")
        return result
    finally:
        for s,h in previous.items():signal.signal(s,h)
        os.umask(oldmask);os.close(fd)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("action",choices=["plan","overlay","compile","plan-bindings","compile-bindings","plan-binding-residuals","compile-binding-residuals","plan-binding-secondary","compile-binding-secondary","plan-engine-unity","overlay-era","compile-engine-unity","plan-common-unity","overlay-common","compile-common-unity","plan-binding-postgres","compile-binding-postgres","plan-cast-buffer","compile-cast-buffer","plan-scalar-operator","compile-scalar-operator","plan-function-cast","compile-function-cast","plan-storage-statistics","compile-storage-statistics"]);p.add_argument("--stage");p.add_argument("--output");p.add_argument("--sdk");p.add_argument("--cp-headers");p.add_argument("--pybind");a=p.parse_args()
    os.umask(0o077)
    try:
        L=load_lock()
        if a.action=="plan":r=plan(L)
        elif a.action=="plan-bindings":r=plan_bindings(L)
        elif a.action=="plan-binding-residuals":r=plan_binding_residuals(L)
        elif a.action=="plan-binding-secondary":r=plan_binding_secondary(L)
        elif a.action=="plan-engine-unity":r=plan_engine_unity(L)
        elif a.action=="plan-common-unity":r=plan_common_unity(L)
        elif a.action=="plan-binding-postgres":r=plan_binding_postgres(L)
        elif a.action=="plan-cast-buffer":r=plan_cast_buffer(L)
        elif a.action=="plan-scalar-operator":r=plan_scalar_operator(L)
        elif a.action=="plan-function-cast":r=plan_function_cast(L)
        elif a.action=="plan-storage-statistics":r=plan_storage_statistics(L)
        else:
            need(a.stage and a.output,"explicit local stage and fresh output required");stage=Path(a.stage).resolve(strict=True);out=Path(a.output).absolute()
            if a.action=="overlay":r=overlay(stage,out,L)
            elif a.action=="overlay-era":r=overlay_era(stage,out,L)
            elif a.action=="overlay-common":r=overlay_common(stage,out,L)
            else:
                need(a.sdk and a.cp_headers and a.pybind,"explicit local SDK and header roots required")
                r=compile_roles(stage,Path(a.sdk).resolve(strict=True),Path(a.cp_headers).resolve(strict=True),Path(a.pybind).resolve(strict=True),out,L,bindings=(a.action=="compile-bindings"),residuals=(a.action=="compile-binding-residuals"),secondary=(a.action=="compile-binding-secondary"),engine=(a.action=="compile-engine-unity"),common=(a.action=="compile-common-unity"),binding_postgres=(a.action=="compile-binding-postgres"),cast_buffer=(a.action=="compile-cast-buffer"),scalar_operator=(a.action=="compile-scalar-operator"),function_cast=(a.action=="compile-function-cast"),storage_statistics=(a.action=="compile-storage-statistics"))
        print(json.dumps({k:v for k,v in r.items() if k!="roles" or a.action in ("plan","plan-bindings","plan-binding-residuals","plan-binding-secondary","plan-engine-unity","plan-common-unity","plan-binding-postgres","plan-cast-buffer","plan-scalar-operator","plan-function-cast","plan-storage-statistics")},sort_keys=True,separators=(",",":")))
        return 0 if r["GO"] else 2
    except (OSError,ValueError,KeyError,InterruptedError,subprocess.SubprocessError) as e:
        print(json.dumps({"GO":False,"stage":a.action,"error":type(e).__name__,"link":False,"guest":False}));return 2
if __name__=="__main__":raise SystemExit(main())
