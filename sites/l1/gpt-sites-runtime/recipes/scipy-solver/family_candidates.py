#!/usr/bin/env python3
"""Offline full solver family source/compile-only candidate reproduction; no link/guest."""
import argparse, collections, hashlib, json, os, resource, signal, stat, subprocess, sys, time
from pathlib import Path
import hashlib as _hashlib, types as _types
# The dispatcher runs entrypoints with -I -B; explicitly load only the exact
# repository-local verifier sibling, without adding a directory to sys.path.
def _load_abi():
    p=Path(__file__).resolve().with_name("abi_candidates.py")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        stable=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
        if not stat.S_ISREG(st.st_mode) or st.st_size!=28237 or stable(st)!=stable(p.lstat()):
            raise ValueError("exact repository-local abi_candidates.py required")
        b=os.pread(fd,28238,0)
        if len(b)!=28237 or _hashlib.sha256(b).hexdigest()!="41a0773d941ff139b1d046fabe6cdfb192fea2b2bb015075b4bb836df813284a" or stable(st)!=stable(os.fstat(fd)) or stable(st)!=stable(p.lstat()):
            raise ValueError("repository-local abi_candidates.py identity mismatch")
    finally:os.close(fd)
    mod=_types.ModuleType("abi_candidates")
    mod.__file__=str(p)
    exec(compile(b,str(p),"exec"),mod.__dict__)
    return mod
ABI=_load_abi(); R=ABI.R
require=R.require
pin=R.pin
def scope_generated_source(src,family,role,common,callback,collision_families):
    """Apply only measured candidate token operations; numeric stage is separate."""
    from collections import Counter
    import re
    prefix="lxsp1153_arpack_" if family=="ARPACK" else "lxsp1153_propack_"+family[-1]+"_"
    names={n:prefix+n for n,ff in collision_families.items() if family in ff}
    edits=[]
    for symbol,target,kind in common:
        require(target==prefix+symbol and symbol not in names,"exact family COMMON namespace")
        m=list(re.finditer(rb'(?m)^struct \{\n([^{}]*?)\n\} '+re.escape(symbol.encode())+rb';$',src))
        require(len(m)==1 and kind in ("external-to-existing-F2PY","private-family-definition"),"exact uninitialized common declaration")
        names[symbol]=target
        if kind=="external-to-existing-F2PY":edits.append([m[0].start(),m[0].start(),b"",b"extern "])
        else:require(symbol=="bbcom_" and family in ("PROPACK-c","PROPACK-z"),"only true private workspace data owner")
    tokenize=re.compile(rb'/\*[\s\S]*?\*/|//[^\r\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[a-zA-Z_][a-zA-Z_0-9]*')
    counts=Counter()
    for m in tokenize.finditer(src):
        name=m[0].decode("latin1")
        if name in names:
            counts[name]+=1;edits.append([m.start(),m.end(),m[0],names[name].encode()])
        elif name in collision_families:
            raise ValueError("unresolved cross-family callable token")
    for symbol,target,kind in common:require(counts[symbol]>=2,"exact declaration and common alias")
    if callback:
        typ={"s":"real","d":"doublereal","c":"complex","z":"doublecomplex"}[family[-1]]
        sig=re.search(rb'(?s)/\* Subroutine \*/ int '+role.encode()+rb'_\((.*?)\)\s*\{',src)
        require(sig and re.search(rb'\bS_fp\s+aprod\b',sig[1]),"actual f2c callback formal")
        ms=list(re.finditer(rb'\(\s*\*\s*aprod\s*\)\s*\(',src))
        require(len(ms)==len(callback),"exact direct callback count")
        for m,c in zip(ms,callback):
            require(c==[src.count(b'\n',0,m.start())+1,typ,8],"exact measured direct callback line and type")
            v=('((void (*)(char *, integer *, integer *, '+typ+' *, '+typ+' *, '+typ+' *, integer *, ftnlen))aprod)(').encode()
            edits.append([m.start(),m.end(),m[0],v])
    out=bytearray();last=0;inverse=[]
    for lo,hi,old,new in sorted(edits):
        require(last<=lo<=hi and src[lo:hi]==old,"exact source span")
        out.extend(src[last:lo]);a=len(out);out.extend(new);inverse.append([a,len(out),new,old]);last=hi
    out.extend(src[last:]);back=bytes(out)
    for lo,hi,v,o in reversed(inverse):
        require(back[lo:hi]==v,"exact inverse span");back=back[:lo]+o+back[hi:]
    require(back==src,"exact original generated source inverse")
    return bytes(out)

import re
def need(v,m):
 if not v:raise ValueError(m)
def mask(s):
 return re.sub(r'/\*[\s\S]*?\*/|//[^\r\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',lambda m:re.sub(r'[^\n\r]',' ',m[0]),s)
def scan_args(s,start):
 # start immediately after opening parenthesis; preserve exact actual argument byte slices
 par=1;bracket=brace=0;quote=None;cuts=[];j=start
 while j<len(s):
  c=s[j]
  if quote:
   if c=='\\':j+=1
   elif c==quote:quote=None
  elif c in ('"',"'"):quote=c
  elif c=='(':par+=1
  elif c==')':
   par-=1
   if par==0:break
  elif c=='[':bracket+=1
  elif c==']':bracket-=1
  elif c=='{':brace+=1
  elif c=='}':brace-=1
  elif c==',' and par==1 and bracket==brace==0:cuts.append(j)
  j+=1
 need(par==0 and bracket==brace==0 and quote is None,'bounded exact call/prototype')
 return cuts,j,[s[x:y].strip() for x,y in zip([start]+[x+1 for x in cuts],cuts+[j])]
def adapt_provider_source(src,expected_counts,NUM):
 s=src.decode('ascii');masked=mask(s);tokens=list(re.finditer(r'\b[A-Za-z_]\w*\b',masked))
 hits={n:sum(t[0]==n for t in tokens) for n in NUM};need({n:c for n,c in hits.items() if c}==expected_counts,'exact known provider token roster')
 edits=[];decl={};declShapes={};seen=set();callproof=[];declproof=[]
 for m in re.finditer(r'(?m)^[ \t]*extern\b[^;]*;',s):
  d=m[0];targets=[n for n in NUM if re.search(r'\b'+n+r'\s*\(',mask(d))]
  if not targets:continue
  pre=re.match(r'([ \t]*extern(?:\s*/\*[\s\S]*?\*/)?\s+)(int|doublereal|real|logical|void)(\s+)',d)
  need(pre is not None,'extern declaration return type shape')
  oldret=pre[2];segstart=pre.end();parts=[];x=segstart;depth=0
  for j in range(segstart,len(d)-1):
   c=d[j]
   if c=='(':depth+=1
   elif c==')':depth-=1
   elif c==',' and depth==0:parts.append([x,j,d[x:j]]);x=j+1
  parts.append([x,len(d)-1,d[x:-1]])
  need(depth==0,'balanced grouped declarations')
  keep=[];split=[];indent=re.match(r'^[ \t]*',d)[0]
  for lo,hi,seg in parts:
   nm=re.match(r'\s*([A-Za-z_]\w*)\s*\(',seg)
   need(nm is not None,'exact declarator shape')
   n=nm[1]
   if n not in targets:keep.append(seg);continue
   argc,drop,ret=NUM[n];cuts,j,args=scan_args(seg,nm.end())
   need(not seg[j+1:].strip() and len(args) in (argc,argc+drop),'actual provider declaration argc')
   actualdrop=len(args)-argc
   need(actualdrop==0 or (drop==actualdrop and all(v.strip()=='ftnlen' for v in args[-actualdrop:])),'only genuine trailing ftnlen')
   need((n in ('scopy_','dcopy_','sbdsqr_','dbdsqr_','daxpy_','dgemm_','zgemm_') and oldret in ('int','void')) or (n=='lsame_' and oldret in ('logical','int')) or (n=='slamch_' and oldret in ('doublereal','real')) or (n in ('dlamch_','ddot_') and oldret=='doublereal'),'actual prior return shape')
   newseg=seg[:cuts[-actualdrop]]+seg[j:] if actualdrop else seg
   shape=(argc,actualdrop,ret,oldret,tuple(re.sub(r'\s+','',v) for v in args))
   need(n not in declShapes or declShapes[n]==shape,'duplicate declaration exact type/arity/length contract')
   declShapes[n]=shape;decl[n]=(argc,actualdrop,ret)
   seen.add(m.start()+lo+nm.start(1))
   declproof.append([n,oldret,ret,len(args),argc,actualdrop,shape[-1],m.start()+lo+nm.start(1)])
   if oldret==ret:keep.append(newseg)
   elif len(parts)==1:split.append(indent+'extern '+ret+' '+newseg.lstrip()+';')
   else:split.append(indent+'extern '+ret+' '+newseg.lstrip()+';')
  need(set(targets)<=set(decl),'every provider declared')
  if keep:
   # Preserve the other declarator slices; only a first removed comma's trivia is discarded.
   kept=pre[0]+keep[0].lstrip()+''.join(','+v for v in keep[1:])+';'
   newd=kept+('' if not split else '\n'+'\n'.join(split))
  else:newd='\n'.join(split)
  if newd!=d:edits.append([m.start(),m.end(),d,newd])
 for t in tokens:
  n=t[0]
  if n not in NUM or t.start() in seen:continue
  need(n in decl,'unbound provider token')
  m=re.match(r'\s*\(',masked[t.end():])
  need(m is not None,'provider token not direct call')
  i=t.end()+m.end();cuts,j,args=scan_args(s,i)
  argc,actualdrop,ret=decl[n]
  need(len(args)==argc+actualdrop,'actual call/prototype agreement')
  if ret=='void':
   prefix=s[s.rfind('\n',0,t.start())+1:t.start()].strip()
   need(prefix=='' and s[j+1:].lstrip().startswith(';'),'discarded actual subroutine result')
  if actualdrop:
   need(all(re.fullmatch(r'\(\s*ftnlen\s*\)\s*[0-9]+',v) for v in args[-actualdrop:]),'only explicit side-effect-free length literal')
   edits.append([t.start(),j+1,s[t.start():j+1],s[t.start():cuts[-actualdrop]]+')'])
  callproof.append([n,len(args),argc,args[:argc],args[argc:],ret])
  seen.add(t.start())
 need(len(seen)==sum(expected_counts.values()),'every actual token either declared or direct call')
 edits.sort();new='';last=0;inv=[]
 for lo,hi,old,repl in edits:
  need(last<=lo<=hi and s[lo:hi]==old,'exact disjoint source spans')
  new+=s[last:lo];x=len(new);new+=repl;inv.append([x,len(new),repl,old]);last=hi
 new+=s[last:];back=new
 for lo,hi,old,repl in reversed(inv):need(back[lo:hi]==old,'inverse exact span');back=back[:lo]+repl+back[hi:]
 need(back==s,'whole source inverse')
 # Reversible source candidate only; further target machine evidence necessary.
 return new.encode('ascii'),edits,inv,declproof,callproof


NUMERIC={"scopy_":(5,0,"void"),"dcopy_":(5,0,"void"),"lsame_":(2,2,"logical"),"sbdsqr_":(15,1,"void"),"dbdsqr_":(15,1,"void"),"slamch_":(1,1,"real"),"dlamch_":(1,1,"doublereal")}
DIRECT={"daxpy_":(6,0,"void"),"ddot_":(5,0,"doublereal"),"dgemm_":(13,2,"void"),"zgemm_":(13,2,"void")}
FAMILIES={"ARPACK":82,"PROPACK-s":12,"PROPACK-d":12,"PROPACK-c":15,"PROPACK-z":15}
WIRE_NAMES={"debug_":96,"timing_":108}
def wrapper(r):
    result='#include "'+r["role"]+'.c"\n'
    result+='_Static_assert(sizeof(void*)==4 && sizeof(U_fp)==4, "wasm32 pointer ABI");\n'
    result+='_Static_assert(sizeof(integer)==4 && _Alignof(integer)==4 && sizeof(logical)==4 && sizeof(ftnlen)==4, "integer logical ftnlen ABI");\n'
    result+='_Static_assert(sizeof(real)==4 && _Alignof(real)==4 && sizeof(doublereal)==8 && _Alignof(doublereal)==8, "real ABI");\n'
    result+='_Static_assert(sizeof(complex)==8 && _Alignof(complex)==4 && sizeof(doublecomplex)==16 && _Alignof(doublecomplex)==8, "complex ABI");\n'
    for old,name,kind in r["common"]:
        if kind=="private-family-definition":
            size={"PROPACK-c":110592,"PROPACK-z":221184}[r["family"]]
            label="private precision COMMON extent"
        else:
            size=96 if old=="debug_" else (124 if r["family"]=="ARPACK" else 108)
            label="historical COMMON extent"
        result+=f'_Static_assert(sizeof({name})=={size}, "{label}");\n'
    return result.encode("ascii")

def validate(meta):
    require(meta["schema"]=="lx.scipy1153.full-family-candidates/v1","exact family schema")
    rows=meta["rows"];require(collections.Counter(r["family"] for r in rows)==FAMILIES,"exact family roster")
    require(len({(r["family"],r["role"]) for r in rows})==136,"unique role")
    require(len(meta["collisionFamilies"])==44 and all(len(set(v))==len(v)>1 and set(v)<=set(FAMILIES) for v in meta["collisionFamilies"].values()),"exact cross-family collision inventory")
    require(sum(len(r["common"]) for r in rows)==140 and sum(len(r["callback"]) for r in rows)==12,"exact COMMON and callback census")
    require(len(meta["providers"])==11 and set(p["definedName"] for p in meta["providers"])==set(NUMERIC)|set(DIRECT),"exact known LP64 provider roster")
    require(len(meta["publicD"])==24 and len({x[0] for x in meta["publicD"]})==24,"exact observed public wire roster")
    for r in rows:
        R.safe_relative(r["family"]);R.safe_relative(r["role"])
        require(all(R.good_pin(r[k]) for k in ("stock","namespace","numeric","final","objectPin","wrapperPin")),"exact measured pins")
        require(set(r["numericCounts"])<=set(NUMERIC) and set(r["direct4Counts"])<=set(DIRECT),"bounded numeric scope")
        require(pin(wrapper(r))==r["wrapperPin"],"exact measured wrapper")
    require(sum(r["objectPin"][0] for r in rows)==1144500,"exact recorded object aggregate")
    return True

def adapt_one(src,r,meta):
    require(pin(src)==r["stock"],"exact stock generated C")
    src=scope_generated_source(src,r["family"],r["role"],r["common"],r["callback"],meta["collisionFamilies"])
    require(pin(src)==r["namespace"],"exact measured namespace/callback source")
    if r["numericCounts"]:src=adapt_provider_source(src,r["numericCounts"],NUMERIC)[0]
    require(pin(src)==r["numeric"],"exact measured numerical source")
    if r["direct4Counts"]:src=adapt_provider_source(src,r["direct4Counts"],DIRECT)[0]
    require(pin(src)==r["final"],"exact measured family source")
    return src

def choose(meta,family):
    require(family in ("ARPACK","PROPACK","all"),"explicit family")
    return [r for r in meta["rows"] if family=="all" or (family=="ARPACK" and r["family"]=="ARPACK") or (family=="PROPACK" and r["family"].startswith("PROPACK-"))]

def verify_source_plan(generated,meta,family):
    generated=Path(generated).resolve(strict=True);results=[]
    for r in choose(meta,family):
        key=r["family"]+"--"+r["role"]
        try:
            b=ABI.read_exact_regular(R.role_dir(generated,r)/"generated.c",r["stock"])
            result=adapt_one(b,r,meta)
            results.append({"role":key,"status":"GO","finalPin":pin(result)})
        except (OSError,ValueError) as e:results.append({"role":key,"status":"HOLD","reason":str(e)})
    return results

def machine(raw,r,meta):
    require(pin(raw)==r["objectPin"],"exact measured compile-only object")
    b=ABI.decode_obj(raw);symbols=b["sym"]
    key=r["family"]+"--"+r["role"]
    d=[v for v in symbols if v[2]==0 and not v[3]&16 and not v[3]&2]
    required=[(name,wire) for name,wire,owner in meta["publicD"] if owner==key]
    for name,wire in required:require(len([s for s in d if s[1]==name and s[5]==wire and not s[3]&1])==1,"actual strong public D")
    known={p["definedName"]:p["wire"] for p in meta["providers"]}
    hits=[]
    for s in symbols:
        name=s[1]
        if s[2]==0 and s[3]&16 and name in known:
            require(s[5]==known[name],"actual known numeric provider wire");hits.append(name)
    commons=[]
    for old,name,kind in r["common"]:
        q=[s for s in symbols if s[1]==name and s[2]==1]
        require(len(q)==1 and bool(q[0][3]&16)==(kind=="external-to-existing-F2PY"),"actual scoped data symbol disposition")
        commons.append(name)
    require(not any(s[1] in ("debug_","timing_","bbcom_") and s[2]==1 and not s[3]&2 for s in symbols),"no unscoped COMMON")
    indirect=b["indirect"]
    if r["callback"]:
        owner=[v for v in d if v[1]==r["role"]+"_"]
        require(len(owner)==1 and len(indirect)==len(r["callback"]) and all(x[0]==owner[0][4] and x[2]==17 and x[4]==[[127]*8,[]] for x in indirect),"actual void-eight callback call_indirect")
    # The exact object SHA anchors all measured relocations. The eight caller rows
    # additionally report actual parser type rows rather than simulate a callback.
    return {"definedPublic":len(required),"knownNumeric":hits,"scopedData":commons,"indirect":indirect,"candidateObjectPin":pin(raw)}

def compile_family(args,meta,plans):
    sdk=Path(args.sdk).resolve(strict=True);R.verify_sdk(args.sdk_archive,sdk,R.read_json("recipe.json")["publicInputs"][2])
    hp=plans["compiler"]["f2cHeader"];h=ABI.read_exact_regular(Path(args.f2c_header).absolute(),hp["pin"]);require(R.git(h)==hp["git"],"genuine pinned f2c header")
    ABI.verify_providers(args.lp64_archive,meta["providers"])
    generated=Path(args.generated).resolve(strict=True);out=R.fresh(args.out);reports=[]
    base_policy=R.child_policy
    def family_child_policy():
        base_policy();resource.setrlimit(resource.RLIMIT_CPU,(15,15))
    R.child_policy=family_child_policy
    deadline=time.monotonic()+300
    for r in choose(meta,args.family):
        key=r["family"]+"--"+r["role"];entry={"role":key,"status":"HOLD"}
        try:
            require(time.monotonic()<deadline,"bounded family total deadline")
            src=adapt_one(ABI.read_exact_regular(R.role_dir(generated,r)/"generated.c",r["stock"]),r,meta)
            d=out/key;d.mkdir(mode=0o700);R.put(d/(r["role"]+".c"),src);R.put(d/"f2c.h",h);R.put(d/"compile.c",wrapper(r))
            obj=d/(r["role"]+".o");dep=d/(r["role"]+".o.d")
            seconds=min(15,deadline-time.monotonic());require(seconds>0,"bounded family total deadline")
            R.run([sdk/"bin/clang","--target=wasm32-wasip1","--sysroot="+str(sdk/"share/wasi-sysroot"),*plans["compiler"]["flags"],"-MD","-MF",dep,"-MT",obj,"-o",obj,"-c",d/"compile.c"],d,d/"compiler.stdout",d/"compiler.stderr",seconds=seconds)
            left,right=ABI.read_exact_regular(dep,cap=65536).decode("utf-8").replace("\\\n"," ").split(":",1)
            require(left==str(obj) and len(right.split())==3 and set(right.split())=={str(d/"compile.c"),str(d/"f2c.h"),str(d/(r["role"]+".c"))},"exact three dependencies")
            raw=ABI.read_exact_regular(obj,cap=16777216);entry["actualObject"]=pin(raw);entry["machine"]=machine(raw,r,meta);entry["status"]="GO"
        except (ValueError,OSError,subprocess.SubprocessError) as e:entry["reason"]=str(e)
        reports.append(entry)
    allgo=all(r["status"]=="GO" for r in reports)
    R.put(out/"report.json",R.json_bytes({"stage":"family-candidate-target-compile-only","roles":reports,"allGO":allgo,"archive":0,"link":0,"guest":0,"historicalArchiveIdentity":False}))
    return allgo

def main(argv=None):
    plans=R.read_json("patch-plan.json");meta=R.read_json("family-candidates.json");R.validate_manifest(R.read_json("sources.json"),plans);validate(meta)
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="command",required=True);s.add_parser("check-manifest")
    v=s.add_parser("verify-source-plan");v.add_argument("generated",type=Path);v.add_argument("--family",choices=("ARPACK","PROPACK","all"),default="all")
    c=s.add_parser("compile-family");c.add_argument("generated",type=Path);c.add_argument("--family",choices=("ARPACK","PROPACK"),required=True)
    for opt in ("sdk","sdk-archive","f2c-header","lp64-archive","out"):c.add_argument("--"+opt,type=Path,required=True)
    a=p.parse_args(argv);os.umask(0o077)
    if a.command=="check-manifest":print("GO: 136 measured family candidates, 11 finite LP64 provider roles, 24 public wire roles");return 0
    if a.command=="verify-source-plan":
        rows=verify_source_plan(a.generated,meta,a.family);print(json.dumps(rows));return 0 if all(r["status"]=="GO" for r in rows) else 1
    return 0 if compile_family(a,meta,plans) else 1
if __name__=="__main__":
    def terminate(signum,frame):raise InterruptedError("terminated")
    signal.signal(signal.SIGTERM,terminate)
    try:sys.exit(main())
    except (ValueError,OSError,InterruptedError) as e:print("HOLD:",e,file=sys.stderr);sys.exit(1)
