"""Low-memory binary assembly of the original LX entry/loop fuel transform.

Requires WABT disassembly for exact loop boundaries. Restricted to the known
WASI command-module shape, with no custom sections, imports of functions only,
and ordinary function types. Refuses other binary layouts instead of guessing.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

MAGIC = b"\0asm\x01\0\0\0"
FUEL = b"__l1_remaining"
SUPPORTED_VALTYPES = frozenset((0x7f,0x7e,0x7d,0x7c,0x7b,0x70,0x6f,0x69))
OP = re.compile(rb"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)\|\s*loop(?:\s|$)")


def need(cond, message):
    if not cond:
        raise ValueError(message)


def u32(buf, pos):
    n = 0
    for i in range(5):
        need(pos+i < len(buf), "truncated u32")
        b = buf[pos+i]
        n |= (b & 127) << (7*i)
        if b < 128:
            need(n <= 0xffffffff, "invalid u32")
            return n,pos+i+1
    raise ValueError("overlong u32")


def leb(n):
    need(0 <= n <= 0xffffffff, "u32 out of range")
    out=bytearray()
    while n>127:
        out.append((n&127)|128)
        n >>= 7
    out.append(n)
    return bytes(out)


def sleb_pos(n):
    out=bytearray()
    while True:
        b=n&127
        n>>=7
        stop=n==0 and not b&64
        out.append(b|(0 if stop else 128))
        if stop:
            return bytes(out)


def pname(buf,pos):
    n,pos=u32(buf,pos)
    need(pos+n<=len(buf),"truncated name")
    return bytes(buf[pos:pos+n]),pos+n


def shape(buf):
    need(bytes(buf[:8])==MAGIC,"not a Wasm 1 module")
    out={}
    p=8
    while p<len(buf):
        sid=buf[p]
        n,start=u32(buf,p+1)
        p=start+n
        need(p<=len(buf) and 0<sid<=13 and sid not in out,"unsupported section shape (including custom sections)")
        out[sid]=(start,p)
    need({1,2,3,5,6,7,10}<=out.keys(),"missing necessary L1 sections")
    return out


def dec_vector(section):
    n,pos=u32(section,0)
    return n,section[pos:]


def find_void_type(section):
    n,p=u32(section,0)
    selected=None
    for k in range(n):
        need(p<len(section) and section[p]==0x60,"not a plain function type")
        pars,p=u32(section,p+1)
        need(p+pars<=len(section) and all(v in SUPPORTED_VALTYPES for v in section[p:p+pars]),"unsupported parametric value type")
        p+=pars
        rets,p=u32(section,p)
        need(p+rets<=len(section) and all(v in SUPPORTED_VALTYPES for v in section[p:p+rets]),"unsupported result value type")
        p+=rets
        if not pars and not rets and selected is None:
            selected=k
    need(p==len(section) and selected is not None,"no retained void Wasm function type")
    return selected


def func_imports(section):
    n,p=u32(section,0)
    for _ in range(n):
        _,p=pname(section,p)
        _,p=pname(section,p)
        need(p<len(section) and section[p]==0,"unsupported non-function import")
        _,p=u32(section,p+1)
    need(p==len(section),"unexpected import bytes")
    return n


def export_names(section):
    n,p=u32(section,0)
    items={}
    for _ in range(n):
        s,p=pname(section,p)
        need(s not in items and p<len(section),"invalid export")
        kind=section[p]
        idx,p=u32(section,p+1)
        items[s]=(kind,idx)
    need(p==len(section),"unexpected export bytes")
    return items


def loop_targets(objdump,path,buf):
    positions=[]
    with tempfile.TemporaryFile() as err:
        with subprocess.Popen([str(objdump),"-d",str(path)],stdout=subprocess.PIPE,
                              stderr=err,bufsize=2**20) as q:
            for line in q.stdout:
                if b"loop" not in line:
                    continue
                match=OP.match(line)
                if not match:
                    continue
                at=int(match.group(1),16)
                code=bytes.fromhex(match.group(2).decode("ascii"))
                need(len(code)>=2 and code[0]==3 and bytes(buf[at:at+len(code)])==code,"WABT loop bytes disagree")
                end=at+len(code)
                need(not positions or positions[-1]<end,"non-monotone loop offsets")
                positions.append(end)
            status=q.wait()
        if status:
            err.seek(0)
            raise ValueError("WABT disassembler failed: "+err.read(512).decode("utf8","replace"))
    return positions


def meter_code(buf,bounds,positions,call,helper,decls):
    start,stop=bounds
    n,p=u32(buf,start)
    need(n==decls,"function/code count mismatch")
    body=bytearray(leb(n+1))
    j=0
    for _ in range(n):
        count,p=u32(buf,p)
        end=p+count
        need(end<=stop and buf[end-1]==11,"invalid code body")
        local,r=u32(buf,p)
        for _ in range(local):
            _,r=u32(buf,r)
            need(r<end and buf[r] in SUPPORTED_VALTYPES,"unsupported local value type")
            r+=1
        need(r<end,"missing original operators")
        begin=j
        while j<len(positions) and positions[j]<end:
            need(positions[j]>r,"WABT loop outside original instruction body")
            j+=1
        body += leb(count+(j-begin+1)*len(call))
        body += buf[p:r]
        body += call
        for target in positions[begin:j]:
            body += buf[r:target]
            body += call
            r=target
        body += buf[r:end]
        p=end
    need(p==stop and j==len(positions),"unused parsed code or loop target")
    body += leb(len(helper))+helper
    return n,body


def transform(input_path,output_path,objdump):
    need(input_path.stat().st_size<=70*2**20,"input beyond diagnostic size bound")
    raw=input_path.read_bytes()
    buf=memoryview(raw)
    sections=shape(buf)
    get=lambda i:buf[slice(*sections[i])]
    typeindex=find_void_type(get(1))
    imported=func_imports(get(2))
    funcs,oldf=dec_vector(get(3))
    globals_,oldg=dec_vector(get(6))
    expr=export_names(get(7))
    need(FUEL not in expr and len(expr)<=64,"already metered or unexpected export count")
    export_count,olde=dec_vector(get(7))
    need(export_count==len(expr),"export vector count mismatch")
    call=b"\x10"+leb(imported+funcs)
    get_g=b"\x23"+leb(globals_)
    set_g=b"\x24"+leb(globals_)
    # local-decl vector 0, exact original LX guard/trap/decrement function, end.
    helper=b"\x00"+get_g+b"\x45\x04\x40\x00\x0b"+get_g+b"\x41\x01\x6b"+set_g+b"\x0b"
    positions=loop_targets(objdump,input_path,buf)
    hooks,newcode=meter_code(buf,sections[10],positions,call,helper,funcs)
    new={
        3:leb(funcs+1)+bytes(oldf)+leb(typeindex),
        6:leb(globals_+1)+bytes(oldg)+b"\x7f\x01\x41"+sleb_pos(5_000_000)+b"\x0b",
        7:leb(export_count+1)+bytes(olde)+leb(len(FUEL))+FUEL+b"\x03"+leb(globals_),
        10:newcode,
    }
    need(hooks>500 and len(positions)>500,"unexpected counts for LX core")
    digest=hashlib.sha256()
    size=0
    with output_path.open("xb",buffering=2**20) as f:
        def put(chunk):
            nonlocal size
            f.write(chunk);digest.update(chunk);size+=len(chunk)
        put(MAGIC)
        for sid in sections:
            payload=new[sid] if sid in new else get(sid)
            put(bytes((sid,))+leb(len(payload)))
            put(payload)
    return {"input_sha256":hashlib.sha256(raw).hexdigest(),"output_bytes":size,
            "output_sha256":digest.hexdigest(),"function_hooks":hooks,"loop_hooks":len(positions),
            "helper_type":typeindex,"helper_index":imported+funcs,"fuel_global":globals_,
            "preserved_memory_section_sha256":hashlib.sha256(get(5)).hexdigest(),
            "original_export_names":[x.decode("utf8","strict") for x in expr]}


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("objdump","input","output"):
        ap.add_argument(n,type=Path)
    a=ap.parse_args()
    print(json.dumps(transform(a.input,a.output,a.objdump),sort_keys=True))
