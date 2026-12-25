#!/usr/bin/env python3
"""Offline genuine numerical and callback ABI candidate compile-only verification."""
import argparse, os, re, signal, stat, subprocess, sys
from pathlib import Path
import hashlib as _hashlib, types as _types
# The dispatcher runs entrypoints with -I -B; explicitly load only the exact
# repository-local verifier sibling, without adding a directory to sys.path.
def _load_reproduce():
    p=Path(__file__).resolve().with_name("reproduce.py")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        stable=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
        if not stat.S_ISREG(st.st_mode) or st.st_size!=23820 or stable(st)!=stable(p.lstat()):
            raise ValueError("exact repository-local reproduce.py required")
        b=os.pread(fd,23821,0)
        if len(b)!=23820 or _hashlib.sha256(b).hexdigest()!="de6830307fdbf24118e24ee1ec14cc1c18be00104cac2b729588c64eaa3619be" or stable(st)!=stable(os.fstat(fd)) or stable(st)!=stable(p.lstat()):
            raise ValueError("repository-local reproduce.py identity mismatch")
    finally:os.close(fd)
    mod=_types.ModuleType("reproduce")
    mod.__file__=str(p)
    exec(compile(b,str(p),"exec"),mod.__dict__)
    return mod
R=_load_reproduce()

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

def decode_obj(b):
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
            n=r.u();u=r.p;r.take(n);data.append([u,r.p]);datapos.append([dp0,u,f])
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
    # Retain actual COMDAT group membership, not linker selection.
    groups=[]
    if 7 in sub:
        r=R(*sub[7]);seen=set()
        for j in range(r.u()):
            name=r.name();flags=r.u();require(name not in seen,"unique COMDAT group");seen.add(name)
            members=[]
            for _ in range(r.u()):
                kind=r.byte();idx=r.u();require(kind<=5,"known COMDAT kind")
                if kind==0:require(idx<len(data),"actual COMDAT data index")
                if kind==1:require(idx in code,"actual COMDAT function body index")
                members.append([kind,idx])
            require(len(set(map(tuple,members)))==len(members),"unique members per group")
            groups.append([name,flags,members])
        r.end()
    cg=defaultdict(list)
    for name,flags,members in groups:
        for kind,idx in members:cg[(kind,idx)].append([name,flags])
    ldspan=sub.get(8)
    require(ldspan is not None,"whole linking U/DEF flag table must be present")
    c_indices=list(code)
    cstarts=[v[1] for v in code.values()]
    dst=[v[0] for v in data]
    def owner(p,ck):
        if ck==10:
            j=bisect_right(cstarts,p)-1
            require(j>=0 and p<code[c_indices[j]][2],"CODE relocation has actual body coordinate")
            return c_indices[j],code[c_indices[j]][2]
        j=bisect_right(dst,p)-1
        require(j>=0 and p<data[j][1],"DATA relocation has actual segment coordinate")
        return j,data[j][1]
    allrefs=[];targets={}; U_refs=defaultdict(Counter); U_witness=defaultdict(list); indirect=[]
    for rn,secid in [("reloc.CODE",10),("reloc.DATA",11)]:
        if rn not in cust:continue
        require(secid in core,"ordinary named relocation target")
        _,lo,hi,_=cust[rn];r=R(lo,hi);dst_sec=r.u();cnt=r.u()
        require(dst_sec==core[secid][0],"actual relocation target section ordinal")
        base=core[secid][1]
        summary=Counter()
        for j in range(cnt):
            rr0=r.p;rt,off,ix=r.u(),r.u(),r.u()
            require(0<=rt<=26,"known SDK34 relocation encoding")
            ad=r.s(10 if rt in (14,15,16,17,22,25) else 5) if rt in (3,4,5,8,9,11,14,15,16,17,21,22,23,25) else None
            require(ix<(len(ty) if rt==6 else len(sym)) and off<core[secid][2]-base,"actual relocation symbol or type index")
            absolute=base+off;fr,end=owner(absolute,secid)
            width=8 if rt in (16,19,22) else (4 if rt in (2,5,8,9,13,23,26) else None)
            if width:require(absolute+width<=end,"fixed-width actual relocation fits owner")
            if secid==10:
                require(absolute>=code[fr][3],"CODE relocation beyond actual local declaration")
            if rt==0 and secid==10:
                vr=R(absolute,end);vr.u()
            summary[rt]+=1
            if rt!=6:allrefs.append([secid,fr,absolute,rt,ix,ad,b[absolute-1] if secid==10 else None])
            if rt==6 and secid==10:indirect.append([fr,absolute,b[absolute-1],ix,ty[ix]])
            if rt!=6 and sym[ix][3]&16:
                cls=0 if secid==10 else 1
                U_refs[ix][(cls,rt)]+=1
                if len(U_witness[ix])<2 or (sym[ix][1]=="xerbla_" and len(U_witness[ix])<16):
                    U_witness[ix].append([cls,rt,off,absolute,fr,ad,rr0,r.p])
        r.end();targets[rn]=[dst_sec,cnt,{str(kind):count for kind,count in summary.items()}]
    return {"allrefs":allrefs,"ty":ty,"typos":typos,"imps":imports,"impos":impos,"sym":sym,"sympos":sympos,
            "code_count":len(code),"data_count":len(data),"targets":targets,"U_refs":U_refs,
            "U_witness":U_witness,"indirect":indirect,"groups":groups,"cg":cg,"linking_symbols_subsection":ldspan,
            "defined_frames_capture_only":code,"function_declaration_positions_only":declpos,
            "data_content_ranges_only":data,"data_framing_positions_only":datapos}


names = {'scopy_': (5, 0, 'void'), 'dcopy_': (5, 0, 'void'), 'lsame_': (2, 2, 'logical'), 'sbdsqr_': (15, 1, 'void'), 'dbdsqr_': (15, 1, 'void'), 'slamch_': (1, 1, 'real'), 'dlamch_': (1, 1, 'doublereal')}

def text_pin(s):
    return R.pin(s.encode())

def numeric_source(b, meta):
    r = {'role': meta['role']}
    s = b.decode('ascii')
    require(text_pin(s) == meta['priorNamespacedPin'], 'pinned previous namespace source')
    edits = []
    decls = []
    calls = []
    for m in re.finditer('(?m)^[ \\t]*extern\\b[^;]*;', s):
        d = m[0]
        for name, (argc, drop, ret) in names.items():
            q = re.search('\\b' + name + '\\s*\\(([^)]*)\\)', d)
            if not q:
                continue
            require(not any((x[0] == m.start() for x in edits)), 'exact pinned numeric source shape')
            args = q[1].split(',')
            require(len(args) == argc + drop, 'exact pinned numeric source shape')
            if drop:
                require(all((v.strip() == 'ftnlen' for v in args[-drop:])), 'exact pinned numeric source shape')
            tgt = name + '(' + ','.join(args[:argc]) + ')'
            pre = d[:q.start()]
            post = d[q.end():]
            indent = re.match('^[ \\t]*', d)[0]
            if name in ('scopy_', 'dcopy_'):
                require(re.fullmatch('[ \\t]*extern /\\* Subroutine \\*/ int ', pre) and post.startswith(','), 'exact pinned numeric source shape')
                new = indent + 'extern void ' + tgt + ';\n' + pre + post[1:].lstrip()
            elif name == 'slamch_' and (not re.fullmatch('[ \\t]*extern doublereal ', pre)):
                require(pre.rstrip().endswith(',') and post == ';', 'exact pinned numeric source shape')
                new = pre.rstrip()[:-1].rstrip() + ';\n' + indent + 'extern real ' + tgt + ';'
            elif name == 'slamch_':
                new = pre.replace('doublereal', 'real') + tgt + post
            elif name in ('sbdsqr_', 'dbdsqr_'):
                require(re.fullmatch('[ \\t]*extern /\\* Subroutine \\*/ int ', pre) and post == ';', 'exact pinned numeric source shape')
                new = pre.replace('int ', 'void ') + tgt + post
            else:
                new = pre + tgt + post
            edits.append([m.start(), m.end(), d, new])
            decls.append([name, argc, drop, ret, m.start()])
    for name, argc, drop, ret, _ in decls:
        for m in re.finditer('\\b' + name + '\\s*\\(', s):
            if any((e[0] <= m.start() < e[1] for e in edits)):
                continue
            i = m.end()
            depth = 1
            quote = None
            cuts = []
            j = i
            while depth:
                c = s[j]
                if quote:
                    if c == '\\':
                        j += 1
                    elif c == quote:
                        quote = None
                elif c in ('"', "'"):
                    quote = c
                elif c == '(':
                    depth += 1
                elif c == ')':
                    depth -= 1
                elif c == ',' and depth == 1:
                    cuts.append(j)
                j += 1
            require(len(cuts) + 1 == argc + drop, 'exact pinned numeric source shape')
            parts = [s[x:y].strip() for x, y in zip([i] + [x + 1 for x in cuts], cuts + [j - 1])]
            if ret == 'void':
                require(s[s.rfind('\n', 0, m.start()) + 1:m.start()].strip() == '' and s[j:].lstrip().startswith(';'), 'exact pinned numeric source shape')
            if drop:
                require(all((re.fullmatch('\\(ftnlen\\)\\s*(1|7)', x) for x in parts[-drop:])), 'exact pinned numeric source shape')
                old = s[m.start():j]
                new = s[m.start():cuts[-drop]] + ')'
                edits.append([m.start(), j, old, new])
            calls.append([name, parts[:argc], parts[argc:], ret])
    edits.sort()
    new = ''
    pos = 0
    inv = []
    for x, y, old, repl in edits:
        require(x >= pos and s[x:y] == old, 'exact pinned numeric source shape')
        new += s[pos:x]
        a = len(new)
        new += repl
        inv.append([a, len(new), repl, old])
        pos = y
    new += s[pos:]
    rest = new
    for x, y, o, n in reversed(inv):
        require(rest[x:y] == o, 'exact pinned numeric source shape')
        rest = rest[:x] + n + rest[y:]
    require(rest == s, 'exact pinned numeric source shape')
    require(len(edits) == meta['editCount'] and [v[0] for v in decls] == meta['providerNames'] and (text_pin(new) == meta['correctedPin']), 'exact measured numeric source adaptation')
    return new.encode('ascii')


def callback_source(b,meta):
    require(pin(b)==meta["old"],"pinned stock callback caller")
    s=b.decode("ascii");role=meta["role"];typ=meta["callbackType"]
    require((role,typ) in (("sgetu0","real"),("zlanbpro","doublecomplex")),"fixed caller/precision")
    sig=re.search(r'(?s)/\* Subroutine \*/ int '+role+r'_\((.*?)\)\s*\{',s)
    require(sig and re.search(r'\bS_fp\s+aprod\b',sig[1]),"actual f2c S_fp formal")
    matches=list(re.finditer(r'\(\s*\*\s*aprod\s*\)\s*\(',s));require(len(matches)==meta["callCount"],"exact callback invocation count")
    edits=[]
    for m in matches:
        replacement='((void (*)(char *, integer *, integer *, '+typ+' *, '+typ+' *, '+typ+' *, integer *, ftnlen))aprod)('
        edits.append([m.start(),m.end(),m[0],replacement])
    c=list(re.finditer(r'(?m)^struct \{\n([^{}]*?)\n\} timing_;$',s));require(len(c)==1,"one uninitialized common")
    edits.append([c[0].start(),c[0].start(),"","extern "])
    tokens=re.compile(r'/\*[\s\S]*?\*/|//[^\r\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[a-zA-Z_][a-zA-Z_0-9]*')
    names=[m for m in tokens.finditer(s) if m[0]=="timing_"];require(len(names)==2,"declaration and macro only")
    for m in names:edits.append([m.start(),m.end(),m[0],meta["common"][0]["name"]])
    out="";last=0;inverse=[]
    for x,y,old,new in sorted(edits):
        require(last<=x and s[x:y]==old,"exact edit geometry")
        out+=s[last:x];a=len(out);out+=new;inverse.append((a,len(out),new,old));last=y
    out+=s[last:];back=out
    for a,b,new,old in reversed(inverse):
        require(back[a:b]==new,"exact edit inverse");back=back[:a]+old+back[b:]
    require(back==s and len(edits)==meta["editCount"] and pin(out.encode())==meta["new"],"exact measured callback source")
    return out.encode()

def machine(raw,meta,previous=None):
    q=decode_obj(raw);sym=q["sym"];role=meta["role"]
    d=[x for x in sym if x[2]==0 and not x[3]&16 and not x[3]&2 and x[1]==role+"_"]
    argc=meta.get("argc",previous["argc"] if previous else None)
    require(len(d)==1 and d[0][5]==[[127]*argc,[127]],"actual public D")
    expect={x["name"] for x in (previous["common"] if previous else meta["common"])}
    actual={x[1] for x in sym if x[2]==1 and x[3]&16}
    require(actual==expect and not any(x[1] in ("timing_","debug_") for x in sym),"family COMMON scope")
    counts={x[1]:[[list(k),v] for k,v in sorted(q["U_refs"][x[0]].items())] for x in sym if x[2]==0 and x[3]&16}
    u={x[1]:x[5] for x in sym if x[2]==0 and x[3]&16}
    if previous is not None:
        require(len(meta["required"])==len(meta["providerNames"]),"fixed role/provider rows")
        for owner,name,wire,refs in meta["required"]:
            require(owner==role and u.get(name)==wire and counts.get(name)==refs,"actual corrected provider wire and calls")
        result={"public":d[0][5],"matchedNumeric":len(meta["required"]),"common":sorted(actual)}
    else:
        calls=q["indirect"];require(len(calls)==meta["callCount"] and all(x[0]==d[0][4] and x[2]==17 and x[4]==[[127]*8,[]] for x in calls),"actual true callback call_indirect frame/type")
        result={"public":d[0][5],"callbackCalls":len(calls),"callbackWire":[[127]*8,[]],"common":sorted(actual)}
    require(pin(raw)==meta["objectPin"],"exact previously measured representative object")
    return result

def verify_providers(archive,rows):
    # Only seven fixed ar local headers and bodies; no archive extraction or full archive-equivalence claim.
    p=Path(archive);require(p.is_file() and not p.is_symlink(),"explicit local provider archive")
    with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as f:
        st=os.fstat(f.fileno());before=R.stable_stamp(st);require(stat.S_ISREG(st.st_mode) and before==R.stable_stamp(p.lstat()) and f.read(8)==b"!<arch>\n","ordinary anchored ar")
        spans=[]
        for x in rows:
            off=x["offset"];n=x["pin"][0];require(off>=8 and off+60+n<=before[3],"bounded member")
            require(all(off+60+n<=a or off>=b for a,b in spans),"disjoint member range");spans.append((off,off+60+n))
            f.seek(off);h=f.read(60);require(len(h)==60 and h[-2:]==b"`\n" and h[:16].decode("ascii").strip().rstrip("/")==x["member"] and int(h[48:58])==n,"exact selected local header")
            b=f.read(n);require(pin(b)==x["pin"],"selected member exact SHA")
            q=decode_obj(b);d=[v for v in q["sym"] if v[1]==x["definedName"] and v[2]==0 and not v[3]&16 and not v[3]&2]
            require(len(d)==1 and d[0][5]==x["wire"],"genuine provider D")
        require(R.stable_stamp(os.fstat(f.fileno()))==before==R.stable_stamp(p.lstat()),"provider archive changed")
    return len(rows)

def validate(meta,plans):
    require(meta["schema"]=="lx.scipy1153.abi-candidates/v1" and len(meta["numeric"])==5 and len(meta["callback"])==2 and len(meta["providers"])==7,"exact representative roster")
    require([x["role"] for x in meta["numeric"]]==[x["role"] for x in plans["representatives"]],"previous representative order")
    require(sum(len(x["required"]) for x in meta["numeric"])==17 and sum(x["callCount"] for x in meta["callback"])==3,"fixed ABI scope")
    providers={x["definedName"]:x["wire"] for x in meta["providers"]}
    require(len(providers)==7 and all(providers[n]==w for r in meta["numeric"] for _,n,w,_ in r["required"]),"exact typed provider crosswalk")
    require([r["role"] for r in meta["callback"]]==["zlanbpro","sgetu0"],"exact callback caller roles")
    for r,p in zip(meta["numeric"],plans["representatives"]):require(r["priorNamespacedPin"]==p["new"],"prior exact COMMON source")
    for r in meta["numeric"]+meta["callback"]:require(R.good_pin(r["objectPin"]),"exact object pin")
    return True

def read_exact_regular(path, expected=None, cap=None):
    # Integrity inputs have exact measured pins; output dependency text has a small explicit cap.
    p=Path(path);require(p.parent.resolve(strict=True)==p.parent.absolute(),"no symlinked input parent")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        st=os.fstat(fd);before=R.stable_stamp(st)
        require(stat.S_ISREG(st.st_mode) and before==R.stable_stamp(p.lstat()),"same regular named file")
        size=st.st_size
        if expected is not None:
            require(R.good_pin(expected) and size==expected[0],"exact measured input length")
        else:
            require(isinstance(cap,int) and 0<=size<=cap,"bounded local output length")
        data=bytearray()
        while len(data)<size:
            part=os.read(fd,min(65536,size-len(data)));require(part,"short local read");data+=part
        require(os.read(fd,1)==b"" and before==R.stable_stamp(os.fstat(fd))==R.stable_stamp(p.lstat()),"sameFD stable local bytes")
        b=bytes(data)
        if expected is not None:require(pin(b)==expected,"exact measured local SHA")
        return b
    finally:os.close(fd)

def compile_candidates(args,meta,plans):
    sdk=Path(args.sdk).resolve(strict=True);R.verify_sdk(args.sdk_archive,sdk,R.read_json("recipe.json")["publicInputs"][2])
    hp=plans["compiler"]["f2cHeader"];h=read_exact_regular(Path(args.f2c_header).absolute(),hp["pin"]);require(R.git(h)==hp["git"],"genuine pinned f2c header")
    verify_providers(args.lp64_archive,meta["providers"])
    generated=Path(args.generated).resolve(strict=True);out=R.fresh(args.out);reports=[]
    jobs=[(r,p) for r,p in zip(meta["numeric"],plans["representatives"])]+[(r,None) for r in meta["callback"]]
    for r,p in jobs:
        role=r["role"];d=out/role;d.mkdir(mode=0o700);entry={"role":role,"status":"HOLD"}
        try:
            src=read_exact_regular(R.role_dir(generated,r)/"generated.c",p["old"] if p is not None else r["old"])
            src=numeric_source(R.transform_c(src,p),r) if p is not None else callback_source(src,r)
            R.put(d/(role+".c"),src);R.put(d/"f2c.h",h);R.put(d/"compile.c",(p["wrapper"] if p is not None else r["wrapper"]).encode("ascii"))
            obj=d/(role+".o");dep=d/(role+".o.d")
            R.run([sdk/"bin/clang","--target=wasm32-wasip1","--sysroot="+str(sdk/"share/wasi-sysroot"),*plans["compiler"]["flags"],"-MD","-MF",dep,"-MT",obj,"-o",obj,"-c",d/"compile.c"],d,d/"compiler.stdout",d/"compiler.stderr")
            left,right=read_exact_regular(dep,cap=65536).decode("utf-8").replace("\\\n"," ").split(":",1)
            require(left==str(obj) and len(right.split())==3 and set(right.split())=={str(d/"compile.c"),str(d/"f2c.h"),str(d/(role+".c"))},"exact three dependencies")
            raw=read_exact_regular(obj,cap=16777216);entry["actualObject"]=pin(raw);entry["machine"]=machine(raw,r,p);entry["status"]="GO"
        except (ValueError,OSError,subprocess.SubprocessError) as e:entry["reason"]=str(e)
        reports.append(entry)
    allgo=all(r["status"]=="GO" for r in reports)
    R.put(out/"report.json",R.json_bytes({"stage":"seven-ABI-candidate-target-compile-only","roles":reports,"allGO":allgo,"archive":0,"link":0,"guest":0,"fullSolverTarget":False}))
    return allgo

def main(argv=None):
    plans=R.read_json("patch-plan.json");meta=R.read_json("abi-candidates.json");R.validate_manifest(R.read_json("sources.json"),plans);validate(meta,plans)
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="command",required=True);s.add_parser("check-manifest")
    v=s.add_parser("verify-providers");v.add_argument("archive",type=Path)
    c=s.add_parser("compile");c.add_argument("generated",type=Path)
    for opt in ("sdk","sdk-archive","f2c-header","lp64-archive","out"):c.add_argument("--"+opt,type=Path,required=True)
    a=p.parse_args(argv);os.umask(0o077)
    if a.command=="check-manifest":print("GO: seven representatives, seventeen numeric wires, three callback calls");return 0
    if a.command=="verify-providers":print("GO:",verify_providers(a.archive,meta["providers"]),"exact selected providers");return 0
    return 0 if compile_candidates(a,meta,plans) else 1

if __name__=="__main__":
    def terminate(signum,frame):raise InterruptedError("terminated")
    signal.signal(signal.SIGTERM,terminate)
    try:sys.exit(main())
    except (ValueError,OSError,InterruptedError) as e:print("HOLD:",e,file=sys.stderr);sys.exit(1)
