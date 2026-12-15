"""Static ABI, constructor and exact metering-only transform verification; no execution."""
import argparse,ast,bisect,hashlib,json,re,runpy
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("mode",choices=("pre","final","baseline-parity"))
p.add_argument("meter",type=Path)
p.add_argument("accepted_baseline",type=Path)
p.add_argument("stripped",type=Path)
p.add_argument("inittab",type=Path)
p.add_argument("objdump",type=Path)
p.add_argument("metered",nargs="?",type=Path)
p.add_argument("--meter-log",type=Path)
a=p.parse_args()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(a.meter.read_bytes())=="fd49f2ba40be693ff8ab583e2fb20c6d187ed98b67c2cfeb5a945bc187936f84"
assert sha(a.objdump.read_bytes())=="da2ecdb49478f65a4ccf9165a775e6f63920f5691d7d2242ed54265a1d59224d"
m=runpy.run_path(str(a.meter))
shape,u32,pname=m["shape"],m["u32"],m["pname"]

def uleb(data,i,signed=False):
    n=s=0
    for _ in range(5):
        b=data[i];i+=1;n|=(b&127)<<s;s+=7
        if not b&128:return (n-(1<<s) if signed and b&64 else n),i
    raise ValueError(i)
def registry_from_wasm(raw,known):
    """Check the known constructor's static append calls, not run WASI."""
    assert raw[:8]==b"\0asm\x01\0\0\0"
    i=8;sections={}
    while i<len(raw):
        sid=raw[i];size,i=uleb(raw,i+1)
        assert sid not in sections and i+size<=len(raw)
        if sid in (10,11):sections[sid]=raw[i:i+size]
        i+=size
    data=sections[11];count,i=uleb(data,0);segments=[]
    for _ in range(count):
        flag,i=uleb(data,i)
        if flag==2:
            ix,i=uleb(data,i);assert ix==0
        if flag in (0,2):
            assert data[i]==65
            off,i=uleb(data,i+1,True)
            assert data[i]==11;i+=1
        else:
            assert flag==1
            off=None
        size,i=uleb(data,i)
        if off is not None:segments.append((off,off+size,data[i:i+size]))
        i+=size
    assert i==len(data)
    segments.sort()
    assert all(v[1]<=w[0] for v,w in zip(segments,segments[1:]))
    starts=[x[0] for x in segments]
    def cname(off):
        k=bisect.bisect_right(starts,off)-1
        if k<0:return b""
        s,e,blob=segments[k]
        if off>=e:return b""
        j=off-s;z=blob.find(b"\0",j,min(len(blob),j+169))
        return blob[j:z] if z>=0 else b""
    code=sections[10];count,i=uleb(code,0)
    assert count>1
    pattern=rb'\x41[\x80-\xff]{0,4}[\x00-\x7f]\x41[\x80-\xff]{0,4}[\x00-\x7f]\x10[\x80-\xff]{0,4}[\x00-\x7f]'
    matches=[]; highest=[]
    for func in range(count):
        size,i=uleb(code,i);code_body=code[i:i+size];i+=size
        if size<len(known)*6:continue
        grouped={}
        for match in re.finditer(pattern,code_body):
            pair=match.group()
            addr,j=uleb(pair,1,True);slot,j=uleb(pair,j+1,True);target,j=uleb(pair,j+1)
            name=cname(addr)
            if re.fullmatch(rb"(?:[A-Za-z_]\w*\.)+[A-Za-z_]\w*",name):
                grouped.setdefault(target,[]).append((name.decode("ascii"),slot))
        for target, rows in grouped.items():
            names=[n for n,_ in rows]
            if names==known:matches.append(rows)
            if len(rows)>15:highest.append((len(rows),len(set(names).intersection(known)),func,target))
    assert i==len(code)
    assert len(matches)==1 and len({slot for _,slot in matches[0]})==len(known),sorted(highest,reverse=True)[:5]
    return matches[0]


def abi(raw):
    sec=shape(raw); get=lambda n:raw[slice(*sec[n])]
    types=get(1); n,i=u32(types,0); signatures=[]
    for _ in range(n):
        assert types[i]==0x60
        a,i=u32(types,i+1); pars=tuple(types[i:i+a]);i+=a
        b,i=u32(types,i); ret=tuple(types[i:i+b]);i+=b
        signatures.append((pars,ret))
    assert i==len(types)
    imports=get(2); n,i=u32(imports,0); calls=[]; function_types=[]
    for _ in range(n):
        mod,i=pname(imports,i); name,i=pname(imports,i)
        assert imports[i]==0
        j,i=u32(imports,i+1)
        function_types.append(signatures[j])
        calls.append((mod.decode(),name.decode(),signatures[j]))
    assert i==len(imports) and len(set(calls))==len(calls)
    dec=get(3); n,i=u32(dec,0)
    for _ in range(n):
        idx,i=u32(dec,i);function_types.append(signatures[idx])
    assert i==len(dec)
    memory=get(5); n,i=u32(memory,0); flags,i=u32(memory,i); min_,i=u32(memory,i); max_,i=u32(memory,i)
    assert (n,flags,min_,max_,i)==(1,1,640,1536,len(memory))
    exports={}
    for name,(kind,index) in m["export_names"](get(7)).items():
        if kind==0: sig=function_types[index]
        elif kind==2: assert index==0; sig=(min_,max_)
        elif kind==3 and name==b"__l1_remaining": continue
        else: raise AssertionError((name,kind,index))
        exports[name.decode()]=(kind,sig)
    return calls,exports

base=a.accepted_baseline.read_bytes()
assert sha(base)=="57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7"
raw=a.stripped.read_bytes()
before=shape(raw)
bp=lambda k:raw[slice(*before[k])]
base_abi=abi(base)
assert abi(raw)==base_abi
assert b"__l1_remaining" not in m["export_names"](bp(7))

if a.mode=="baseline-parity":
    assert a.metered and sha(raw)=="e307749493b2b4787940203edf423f7f6ee1edb705c803eb60a2414dfb0cbd2e"
    final=a.metered.read_bytes()
    def only_measurement(x):
        sec=shape(x)
        # DataCount is allowed to differ only in this reference parity check;
        # compare every other byte and validate both complete binaries separately.
        return [(k,x[slice(*v)]) for k,v in sec.items() if k!=12]
    assert only_measurement(base)==only_measurement(final)
    print(json.dumps({"mode":a.mode,"exact":base==final,"matches_except_DataCount":True,
                      "reference_sha256":sha(base),"recomputed_sha256":sha(final),"no_guest":True}))
else:
    c=a.inittab.read_bytes()
    assert sha(c)=="7ed6d27ebcba673218ec86ff64573768462befde1adf177775883340fa5101d2"
    expected=[n.decode() for n in re.findall(rb'PyImport_AppendInittab\("([A-Za-z0-9_.]+)", ctx_\d+\)',c)]
    assert len(expected)==len(set(expected))==146
    old_names=expected[:137]
    old_observed=registry_from_wasm(base,old_names)
    assert sha(json.dumps(old_observed,separators=(",",":")).encode())=="9c54c6e07a7e22eaa2b55fc71a4b3dfeac155640982a56c44a42d1efd1457805"
    observed=registry_from_wasm(raw,expected)
    receipt={"scope":"static_no_guest", "mode":a.mode,"baseline_sha256":sha(base),
             "stripped_sha256":sha(raw),"preserved_qualified_imports":len(base_abi[0]),
             "preserved_exports":sorted(base_abi[1]),"initial_memory_bytes":41943040,
             "max_memory_bytes":100663296,"baseline_registrations":len(old_observed),
             "candidate_registrations":len(observed),"ordered_registration_names_preserved":True}
    if a.mode=="final":
        assert a.metered
        final=a.metered.read_bytes(); assert len(final)<=64*1024*1024
        after=shape(final); ap=lambda k:final[slice(*after[k])]
        assert abi(final)==base_abi
        assert registry_from_wasm(final,expected)==observed
        oldg,_=m["dec_vector"](bp(6)); newg,h=m["dec_vector"](ap(6))
        assert newg==oldg+1 and bytes(h).endswith(b"\x7f\x01\x41"+m["sleb_pos"](5_000_000)+b"\x0b")
        orig_exports=m["export_names"](bp(7)); now_exports=m["export_names"](ap(7))
        assert now_exports.pop(b"__l1_remaining")== (3,oldg) and now_exports==orig_exports
        oldf,f=m["dec_vector"](bp(3)); newf,q=m["dec_vector"](ap(3))
        assert newf==oldf+1
        def indices(data,count):
            ret=[]; i=0
            for _ in range(count):
                index,i=u32(data,i); ret.append(index)
            assert i==len(data)
            return ret
        prior_types=indices(f,oldf); final_types=indices(q,newf)
        assert final_types==prior_types+[m["find_void_type"](bp(1))]
        imp=m["func_imports"](bp(2))
        call=b"\x10"+m["leb"](oldf+imp)
        get=b"\x23"+m["leb"](oldg);put=b"\x24"+m["leb"](oldg)
        helper=b"\0"+get+b"\x45\x04\x40\x00\x0b"+get+b"\x41\x01\x6b"+put+b"\x0b"
        nb,ne=after[10]
        nn,j=u32(final,nb)
        assert nn==oldf+1
        for _ in range(oldf):
            size,j=u32(final,j);stop=j+size
            nlocals,ops=u32(final,j)
            for _ in range(nlocals):
                _,ops=u32(final,ops)
                assert final[ops] in m["SUPPORTED_VALTYPES"]
                ops+=1
            assert final[ops:ops+len(call)]==call
            j=stop
        helper_n,j=u32(final,j);assert final[j:j+helper_n]==helper and j+helper_n==ne
        # WABT canonicalizes padded LEBs. Check all decoded loop positions,
        # not a byte-diff of stripped code that would wrongly count padding.
        targets=m["loop_targets"](a.objdump,a.metered,memoryview(final))
        assert all(final[pos:pos+len(call)]==call for pos in targets)
        assert a.meter_log is not None
        metrics=ast.literal_eval(a.meter_log.read_text())
        assert metrics=={"functions":oldf,"loop_headers":len(targets)}
        receipt.update(metered_sha256=sha(final),metered_bytes=len(final),entry_hooks=oldf,loop_hooks=len(targets),
                      exact_helper_verified=True,canonical_round_trip=True)
    print(json.dumps(receipt,sort_keys=True))
