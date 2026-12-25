#!/usr/bin/env python3
"""Measured provider ABI correction of affected solver family candidates; no link/guest."""
import argparse, collections, hashlib, json, os, resource, signal, stat, subprocess, sys, time
from pathlib import Path
import hashlib as _hashlib, types as _types
# The dispatcher runs entrypoints with -I -B; explicitly load only the exact
# repository-local verifier sibling, without adding a directory to sys.path.
def _load_family():
    p=Path(__file__).resolve().with_name("family_candidates.py")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        stable=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
        if not stat.S_ISREG(st.st_mode) or st.st_size!=19073 or stable(st)!=stable(p.lstat()):
            raise ValueError("exact repository-local family_candidates.py required")
        b=os.pread(fd,19074,0)
        if len(b)!=19073 or _hashlib.sha256(b).hexdigest()!="9359bea1f92476003e656260ec71b4812ace07fa5868a04466a592f8df3a471d" or stable(st)!=stable(os.fstat(fd)) or stable(st)!=stable(p.lstat()):
            raise ValueError("repository-local family_candidates.py identity mismatch")
    finally:os.close(fd)
    mod=_types.ModuleType("family_candidates")
    mod.__file__=str(p)
    exec(compile(b,str(p),"exec"),mod.__dict__)
    return mod
FAMILY=_load_family(); ABI=FAMILY.ABI; R=FAMILY.R
require=R.require
pin=R.pin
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
def adapt_measured_numeric_source(src,providers,expected_counts):
 NUM=providers
 need(set(NUM)==set(expected_counts) and all(isinstance(v,(tuple,list)) and len(v)==4 and v[0]>0 and v[1] in (0,1,2,3,4) and v[2] in ('void','real','doublereal') and v[3] in ('int','doublereal') for v in NUM.values()),'exact measured provider contract')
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
   argc,drop,ret,expectedOldRet=NUM[n];cuts,j,args=scan_args(seg,nm.end())
   need(not seg[j+1:].strip() and len(args)==argc+drop,'actual measured caller declaration argc')
   actualdrop=len(args)-argc
   need(actualdrop==0 or (drop==actualdrop and all(v.strip()=='ftnlen' for v in args[-actualdrop:])),'only genuine trailing ftnlen')
   need(oldret==expectedOldRet,'actual measured caller return shape')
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
  originalCall=s[t.start():j+1];newCall=s[t.start():cuts[-actualdrop]]+')' if actualdrop else originalCall
  cast=ret=='real' and NUM[n][3]=='doublereal'
  if cast:newCall='(doublereal)('+newCall+')'
  if newCall!=originalCall:edits.append([t.start(),j+1,originalCall,newCall])
  callproof.append([n,len(args),argc,args[:argc],args[argc:],ret,'consumer-double-promotion' if cast else None])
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


# Structural Wasm provider evidence only; no instruction execution or full link.
import hashlib, json
from bisect import bisect_right
from collections import Counter, defaultdict

def require(ok, why):
    if not ok:
        raise ValueError(why)

def canonical(o):
    return (json.dumps(o,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)+'\n').encode("ascii")

def pin(b):
    return [len(b),hashlib.sha256(b).hexdigest()]


# Fail closed on multi-byte/ref value types and unknown negative block types:
# in this ordinary one-object data-only scope, don't consume their bytes as opcodes.
SIMPLE_VALTYPE=(127,126,125,124,123,112,111,105)

def one_known_value_type(r,where):
    v=r.byte()
    require(v in SIMPLE_VALTYPE,"unsupported "+where+" value type in bounded ordinary decoder")
    return v

def one_known_block_type(r,type_count):
    v=r.byte()
    if v==0x40 or v in SIMPLE_VALTYPE:
        return v
    r.p-=1
    v=r.s()
    require(0<=v<type_count,"unsupported block/try type: not ordinary single-byte or defined TYPE index")
    return v

def decode_provider_structure(b):
    class R:
        def __init__(self,p,e):require(0<=p<=e<=len(b),"bounded Wasm region");self.p=p;self.e=e
        def byte(self):
            require(self.p<self.e,"bounded Wasm byte")
            v=b[self.p];self.p+=1;return v
        def take(self,n):
            require(0<=n<=self.e-self.p,"bounded Wasm span")
            v=b[self.p:self.p+n];self.p+=n;return v
        def u(self):
            n=0
            for j in range(5):
                v=self.byte();n|=(v&127)<<(7*j)
                if not v&128:
                    require(n<=0xffffffff,"u32 range")
                    return n
            raise ValueError("invalid Wasm u32 LEB")
        def s(self,nbytes=5):
            n=0
            for j in range(nbytes):
                v=self.byte();n|=(v&127)<<(7*j)
                if not v&128:return n-(1<<(7*(j+1))) if v&64 else n
            raise ValueError("invalid Wasm signed LEB")
        def name(self): return self.take(self.u()).decode("utf-8","strict")
        def end(self): require(self.p==self.e,"Wasm field consumed full scope")
    def limits(r):
        f=r.u();require(f in (0,1,2,3),"scope 32-bit Wasm limits")
        a=r.u();h=r.u() if f&1 else None
        require(h is None or a<=h,"Wasm limit order")
        return [f,a,h]
    def const_expr(r):
        op=r.byte()
        if op==0x41:r.s()
        elif op==0x42:r.s(10)
        elif op==0x43:r.take(4)
        elif op==0x44:r.take(8)
        elif op in (0x23,0xd2):r.u()
        elif op==0xd0:r.s()
        else:raise ValueError("unobserved constant expression "+hex(op))
        require(r.byte()==0x0b,"constant end")
    require(b[:8]==b"\0asm\x01\0\0\0","Wasm magic and version")
    r=R(8,len(b));core={};cust={};physical=[]
    while r.p<r.e:
        k=r.byte();size=r.u();lo=r.p;hi=lo+size
        require(k<=13 and hi<=r.e and len(physical)<96,"bounded whole physical section")
        idx=len(physical)
        if k==0:
            s=R(lo,hi);name=s.name()
            require(name not in cust,"unique custom section names")
            cust[name]=[idx,s.p,hi,lo]
        else:
            require(k not in core,"unique core section")
            core[k]=[idx,lo,hi];name=None
        physical.append([k,name,lo,hi]);r.p=hi
    require("linking" in cust and 8 not in core,"actual relocatable linking with no implicit start")
    ty=[];typos=[]
    if 1 in core:
        r=R(*core[1][1:])
        for _ in range(r.u()):
            t0=r.p
            require(r.byte()==0x60,"ordinary function type")
            vp=list(r.take(r.u()));vr=list(r.take(r.u()))
            require(all(x in SIMPLE_VALTYPE for x in vp+vr),"bounded ordinary types")
            ty.append([vp,vr]);typos.append([t0,r.p])
        r.end()
    imports={i:[] for i in range(5)};impos={i:[] for i in range(5)}
    if 2 in core:
        r=R(*core[2][1:])
        for _ in range(r.u()):
            i0=r.p;m,n,k=r.name(),r.name(),r.byte()
            require(k in imports,"known import role")
            if k==0: d=r.u();require(d<len(ty),"actual imported function type")
            if k==1: d=[r.byte(),limits(r)]
            if k==2: d=limits(r)
            if k==3: d=[r.byte(),r.byte()]
            if k==4: d=[r.byte(),r.u()];require(d[1]<len(ty) and d[0]==0,"actual imported tag shape")
            imports[k].append([m,n,d]);impos[k].append([i0,r.p])
        r.end()
    decl=[];declpos=[]
    if 3 in core:
        r=R(*core[3][1:])
        for _ in range(r.u()):
            d0=r.p;decl.append(r.u());declpos.append([d0,r.p])
        r.end()
        require(all(i<len(ty) for i in decl),"actual function declaration type")
    code={}
    if 10 in core:
        r=R(*core[10][1:])
        require(r.u()==len(decl),"function declaration/body count equality")
        for j,ti in enumerate(decl):
            fs=r.p;z=r.u();s=r.p;e=s+z
            require(s<e<=r.e and b[e-1]==0x0b,"whole actual function body ending in end")
            h=R(s,e)
            for _ in range(h.u()):h.u();one_known_value_type(h,"local")
            code[j+len(imports[0])]=[fs,s,e,h.p,ti]
            r.p=e
        r.end()
    require(len(code)==len(decl),"no declaration without code body")
    glob=[];tab=[];tag=[]
    if 4 in core:
        r=R(*core[4][1:]);tab=[[r.byte(),limits(r)] for _ in range(r.u())];r.end()
    if 6 in core:
        r=R(*core[6][1:])
        for _ in range(r.u()):glob.append([r.byte(),r.byte()]);const_expr(r)
        r.end()
    if 13 in core:
        r=R(*core[13][1:]);tag=[[r.byte(),r.u()] for _ in range(r.u())];r.end()
        require(all(a==0 and i<len(ty) for a,i in tag),"actual defined tag type")
    data=[];datapos=[]
    if 11 in core:
        r=R(*core[11][1:])
        for _ in range(r.u()):
            dp0=r.p;f=r.u();require(f in (0,1,2),"ordinary DATA segment flags")
            if f==2:r.u()
            if f!=1:const_expr(r)
            n=r.u();u=r.p;require(0<=n<=r.e-r.p,"actual DATA payload extent");r.p+=n;data.append([u,r.p]);datapos.append([dp0,u,f])
        r.end()
    _,lo,hi,_=cust["linking"];r=R(lo,hi);require(r.u()==2,"actual linking version 2")
    sub={}
    while r.p<r.e:
        k=r.byte();n=r.u()
        require(k not in sub and r.p+n<=r.e,"whole unique linking subsection")
        sub[k]=[r.p,r.p+n];r.p+=n
    sym=[];sympos=[]
    immap={0:0,2:3,4:4,5:1}
    if 8 in sub:
        r=R(*sub[8])
        for j in range(r.u()):
            s0=r.p;k,fl=r.byte(),r.u()
            if k in (0,2,4,5):
                ix=r.u(); imp=imports[immap[k]];origin=None
                if fl&16:
                    require(ix<len(imp),"undefined typed import physical index")
                    mod,derived,ir=imp[ix];name=r.name() if fl&64 else derived;origin=[mod,derived]
                    actual_type=ty[ir] if k==0 else (ty[ir[1]] if k==4 else ir)
                else:
                    name=r.name()
                    if k==0:
                        require(ix in code,"defined function has actual body")
                        actual_type=ty[code[ix][4]]
                    elif k==2:
                        require(len(imp)<=ix<len(imp)+len(glob),"defined global physical index")
                        actual_type=glob[ix-len(imp)]
                    elif k==4:
                        require(len(imp)<=ix<len(imp)+len(tag),"defined tag physical index")
                        actual_type=ty[tag[ix-len(imp)][1]]
                    else:
                        require(len(imp)<=ix<len(imp)+len(tab),"defined table physical index")
                        actual_type=tab[ix-len(imp)]
                row=[j,name,k,fl,ix,actual_type,origin]
            elif k==1:
                name=r.name();ix=None
                if not fl&16:
                    d,offset,n=r.u(),r.u(),r.u()
                    require(d<len(data) and offset+n<=data[d][1]-data[d][0],"actual defined DATA extent")
                    dp=data[d][0]+offset
                    ix=[d,offset,n,dp]
                row=[j,name,k,fl,ix,None,None]
            elif k==3:
                ix=r.u();require(ix<len(physical),"section symbol physical ordinal")
                row=[j,"(section)",k,fl,ix,None,None]
            else:raise ValueError("unknown linking symbol kind "+str(k))
            sym.append(row);sympos.append([s0,r.p])
        r.end()
    return {"sym":sym,"ty":ty,"code":code,"data":data,"CODE":len(code),"DATA":len(data),"symbolCount":len(sym),"sections":physical}


SCOPY_OLD="/* Subroutine */ int s_copy(char *, char *, ftnlen, ftnlen);"
SCOPY_NEW="/* Subroutine */ void s_copy(char *, char *, ftnlen, ftnlen);"
def scopy_calls(s,signature):
    ms=mask(s);ts=list(re.finditer(r'\bs_copy\b',ms));out=[]
    require(s.count(signature)==1,"one exact block-scope declaration")
    lo=s.index(signature);hi=lo+len(signature);seen=0
    for t in ts:
        m=re.match(r'\s*\(',ms[t.end():]);require(m is not None,"direct s_copy token")
        _,end,args=scan_args(s,t.end()+m.end())
        if lo<=t.start()<end+1<=hi:
            require(args==["char *","char *","ftnlen","ftnlen"],"exact four declaration types");seen+=1
        else:
            require(len(args)==4 and s[s.rfind('\n',0,t.start())+1:t.start()].strip()=="" and s[end+1:].lstrip().startswith(";"),"discarded standalone four-argument result")
            out.append([args,s[t.start():end+1]])
    require(seen==1 and len(ts)==len(out)+1,"complete actual declaration and calls")
    return out
def wire(spec):
    argc,drop,ret,old=spec
    return [[127]*(argc+drop),[127] if old=="int" else [124]],[[127]*argc,[] if ret=="void" else [125] if ret=="real" else [124]]
def validate(meta,family):
    require(meta["schema"]=="lx.scipy1153.measured-provider-corrected-family/v1","exact correction schema")
    old={(r["family"],r["role"]):r for r in family["rows"]};rows=meta["rows"]
    require(len(old)==136 and len(rows)==len({(r["family"],r["role"]) for r in rows})==71,"exact role partition")
    require(sum(r["family"]=="ARPACK" for r in rows)==41 and sum(r["family"].startswith("PROPACK-") for r in rows)==30,"exact family counts")
    require(sum(r["sCopyMid"] is not None for r in rows)==12 and sum(len(r["providers"]) for r in rows)==277,"exact mismatch occurrence scope")
    p={x["name"]:x for x in meta["providerStructural"]};require(len(p)==len({x["offset"] for x in p.values()})==92,"distinct structural provider roles")
    rt=meta["runtime"];require(rt["name"]=="s_copy" and rt["wire"]==[[127]*4,[]],"actual runtime provider")
    for r in rows:
        o=old[(r["family"],r["role"])];require(r["priorSource"]==o["final"] and r["priorObject"]==o["objectPin"] and r["wrapperPin"]==o["wrapperPin"],"prior exact candidate")
        require(all(R.good_pin(r[k]) for k in ("priorSource","newSource","priorObject","newObject","wrapperPin")) and r["newSource"]!=r["priorSource"] and r["newObject"]!=r["priorObject"],"changed measured pins")
        for name,v in r["providers"].items():
            u,d=wire(v)
            if name=="s_copy":require(r["sCopyMid"] is not None and u==rt["expectedCaller"] and d==rt["wire"],"actual runtime contract")
            else:require(u==p[name]["expectedCaller"] and d==p[name]["actualProvider"],"actual structural provider contract")
    require({n for r in rows for n in r["providers"]}==set(p)|{"s_copy"},"complete finite correction names")
    return True
def corrected_source(src,r):
    require(pin(src)==r["priorSource"],"exact first-family candidate source")
    providers=dict(r["providers"]);calls=None
    if "s_copy" in providers:
        require(providers.pop("s_copy")==[4,0,"void","int"] and r["sCopyMid"] is not None,"actual s_copy candidate")
        s=src.decode("ascii");calls=scopy_calls(s,SCOPY_OLD);require(calls,"actual s_copy uses")
        lo=s.index(SCOPY_OLD);mid=(s[:lo]+SCOPY_NEW+s[lo+len(SCOPY_OLD):]).encode()
        require(pin(mid)==r["sCopyMid"] and scopy_calls(mid.decode(),SCOPY_NEW)==calls,"exact builtin declaration-only adaptation")
        src=mid
    else:require(r["sCopyMid"] is None,"no unexpected runtime edit")
    counts={n:len(re.findall(r'\b'+re.escape(n)+r'\b',mask(src.decode("ascii")))) for n in providers}
    require(all(v>=2 for v in counts.values()),"actual declaration and calls")
    final=adapt_measured_numeric_source(src,providers,counts)[0]
    if calls is not None:require(scopy_calls(final.decode(),SCOPY_NEW)==calls,"all four-arg calls unchanged")
    require(pin(final)==r["newSource"],"exact measured corrected source")
    return final
def choose(meta,group):
    return [r for r in meta["rows"] if group=="all" or (group=="ARPACK" and r["family"]=="ARPACK") or (group=="PROPACK" and r["family"].startswith("PROPACK-"))]
def member(b,off):
    h=b[off:off+60]
    require(off>=8 and len(h)==60 and h[-2:]==bytes((96,10)) and h[48:58].strip().isdigit(),"ordinary ar member")
    n=int(h[48:58]);end=off+60+n+(n&1)
    require(0<n<=2097152 and end<=len(b),"bounded selected member")
    return h,b[off+60:off+60+n],end
def D_matches(raw,name,wire):
    v=decode_provider_structure(raw);d=[x for x in v["sym"] if x[1]==name and x[2]==0 and not x[3]&16 and not x[3]&2 and not x[3]&1 and x[4] in v["code"]]
    require(len(d)==1 and d[0][5]==wire,"actual selected strong provider wire")
def verify_providers(meta,lp64,runtime):
    # Cold verifier checks exact locally supplied archive pins, then selected
    # actual structural definitions. Prior finite inspection used sparse reads.
    b=ABI.read_exact_regular(Path(lp64).absolute(),meta["archivePins"]["lp64"]);require(b[:8]==b"!<arch>\n","ordinary exact archive")
    spans=[]
    for p in meta["providerStructural"]:
        off=p["offset"];h,raw,end=member(b,off)
        require(all(end<=a or off>=c for a,c in spans),"disjoint selected members");spans.append((off,end));D_matches(raw,p["name"],p["actualProvider"])
    del b
    b=ABI.read_exact_regular(Path(runtime).absolute(),meta["archivePins"]["runtime"]);require(b[:8]==b"!<arch>\n","ordinary runtime archive")
    r=meta["runtime"];h,raw,_=member(b,r["offset"]);require(h[:16].decode().strip().rstrip("/")==r["member"] and pin(raw)==r["pin"],"exact runtime member")
    D_matches(raw,r["name"],r["wire"]);return len(spans)+1
def input_source(generated,r,family):
    prior=next(x for x in family["rows"] if (x["family"],x["role"])==(r["family"],r["role"]))
    stock=ABI.read_exact_regular(R.role_dir(generated,prior)/"generated.c",prior["stock"])
    return corrected_source(FAMILY.adapt_one(stock,prior,family),r),prior
def verify_source(args,meta,family):
    root=Path(args.generated).resolve(strict=True);rows=[]
    for r in choose(meta,args.family):
        key=r["family"]+"--"+r["role"]
        try:
            src,_=input_source(root,r,family);rows.append({"role":key,"status":"GO","pin":pin(src)})
        except (ValueError,OSError) as e:rows.append({"role":key,"status":"HOLD","reason":str(e)})
    return rows
def compile_corrected(args,meta,family,plans):
    sdk=Path(args.sdk).resolve(strict=True);R.verify_sdk(args.sdk_archive,sdk,R.read_json("recipe.json")["publicInputs"][2])
    hp=plans["compiler"]["f2cHeader"];h=ABI.read_exact_regular(Path(args.f2c_header).absolute(),hp["pin"]);require(R.git(h)==hp["git"],"genuine pinned f2c header")
    verify_providers(meta,args.lp64_archive,args.runtime_archive)
    generated=Path(args.generated).resolve(strict=True);out=R.fresh(args.out);reports=[]
    base_policy=R.child_policy
    def limited():base_policy();resource.setrlimit(resource.RLIMIT_CPU,(15,15))
    R.child_policy=limited;deadline=time.monotonic()+300
    for r in choose(meta,args.family):
        key=r["family"]+"--"+r["role"];entry={"role":key,"status":"HOLD"}
        try:
            require(time.monotonic()<deadline,"bounded total deadline")
            src,prior=input_source(generated,r,family);d=out/key;d.mkdir(mode=0o700)
            R.put(d/(r["role"]+".c"),src);R.put(d/"f2c.h",h);w=FAMILY.wrapper(prior);require(pin(w)==r["wrapperPin"],"exact wrapper");R.put(d/"compile.c",w)
            obj=d/(r["role"]+".o");dep=d/(r["role"]+".o.d");seconds=min(15,deadline-time.monotonic());require(seconds>0,"bounded deadline")
            R.run([sdk/"bin/clang","--target=wasm32-wasip1","--sysroot="+str(sdk/"share/wasi-sysroot"),*plans["compiler"]["flags"],"-MD","-MF",dep,"-MT",obj,"-o",obj,"-c",d/"compile.c"],d,d/"compiler.stdout",d/"compiler.stderr",seconds=seconds)
            lhs,rhs=ABI.read_exact_regular(dep,cap=65536).decode().replace("\\\n"," ").split(":",1)
            require(lhs==str(obj) and len(rhs.split())==3 and set(rhs.split())=={str(d/"compile.c"),str(d/(r["role"]+".c")),str(d/"f2c.h")},"exact three local dependencies")
            raw=ABI.read_exact_regular(obj,cap=16777216);entry["actualObject"]=pin(raw);require(pin(raw)==r["newObject"],"exact measured corrected object")
            v=ABI.decode_obj(raw);u={x[1]:x for x in v["sym"] if x[2]==0 and x[3]&16}
            for n,c in r["providers"].items():require(n in u and u[n][5]==wire(c)[1] and sum(v["U_refs"][u[n][0]].values())>0,"actual corrected callable U and relocation")
            entry["verifiedCorrectedWires"]=len(r["providers"]);entry["status"]="GO"
        except (ValueError,OSError,subprocess.SubprocessError) as e:entry["reason"]=str(e)
        reports.append(entry)
    good=all(r["status"]=="GO" for r in reports)
    R.put(out/"report.json",R.json_bytes({"stage":"measured-provider-corrected-target-compile-only","roles":reports,"allGO":good,"archive":0,"link":0,"guest":0,"historicalArchiveIdentity":False}))
    return good
def main(argv=None):
    family=R.read_json("family-candidates.json");meta=R.read_json("provider-corrections.json");plans=R.read_json("patch-plan.json");FAMILY.validate(family);validate(meta,family)
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="command",required=True);s.add_parser("check-manifest")
    v=s.add_parser("verify-providers");v.add_argument("--lp64-archive",required=True,type=Path);v.add_argument("--runtime-archive",required=True,type=Path)
    v=s.add_parser("verify-source-plan");v.add_argument("generated",type=Path);v.add_argument("--family",choices=("ARPACK","PROPACK","all"),default="all")
    c=s.add_parser("compile-corrections");c.add_argument("generated",type=Path);c.add_argument("--family",choices=("ARPACK","PROPACK"),required=True)
    for opt in ("sdk","sdk-archive","f2c-header","lp64-archive","runtime-archive","out"):c.add_argument("--"+opt,type=Path,required=True)
    a=p.parse_args(argv);os.umask(0o077)
    if a.command=="check-manifest":print("GO: 71 changed measured candidates, 93 provider roles, 277 former mismatch occurrences; finite direct boundary");return 0
    if a.command=="verify-providers":print("GO:",verify_providers(meta,a.lp64_archive,a.runtime_archive),"selected actual provider definitions");return 0
    if a.command=="verify-source-plan":
        rows=verify_source(a,meta,family);print(json.dumps(rows));return 0 if all(r["status"]=="GO" for r in rows) else 1
    return 0 if compile_corrected(a,meta,family,plans) else 1
if __name__=="__main__":
    def terminate(signum,frame):raise InterruptedError("terminated")
    signal.signal(signal.SIGTERM,terminate)
    try:sys.exit(main())
    except (ValueError,OSError,InterruptedError) as e:print("HOLD:",e,file=sys.stderr);sys.exit(1)
