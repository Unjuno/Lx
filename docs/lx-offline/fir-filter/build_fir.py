"""Derive SciPy's original scalar-denominator FIR path and SOS frequency check."""
import ast
from pathlib import Path
from hashlib import sha256
import sys
from io import BytesIO
from zipfile import ZipFile, ZipInfo, ZIP_STORED

SOS_PIN="4a31d832f6f29d6259304fc684ddc7cb3fc730aeca9e3f20b4687de1b492d5e2"
UPSTREAM="ae162c8d1c43ee90fae826ab9f9232425bf66042b84d97fcd808b270d9309a51"

def generate(src,sos):
    code=sos.read_bytes()
    if sha256(code).hexdigest()!=SOS_PIN:raise ValueError("incorrect verified SOS source recipe")
    scope={}
    exec(compile(code,str(sos),"exec"),scope)
    files=scope["generate"](src)
    b=(src/"_signaltools.py").read_bytes()
    if sha256(b).hexdigest()!=UPSTREAM:raise ValueError("incorrect upstream SciPy signaltools source")
    text=b.decode()
    lines=text.splitlines(keepends=True)
    nodes={n.name:n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
    def span(name):
        n=nodes[name]
        return "".join(lines[min([n.lineno]+[d.lineno for d in n.decorator_list])-1:n.end_lineno])
    files["_signaltools.py"]=("import numpy as np\nfrom scipy._lib._array_api import array_namespace, xp_size\n\n"+
                              span("_validate_x")+"\n\n"+span("lfilter")).encode()
    files["__init__.py"]+=b"""
from ._signaltools import lfilter as _upstream_lfilter

@wraps(_upstream_lfilter)
def lfilter(b,a,x,axis=-1,zi=None):
    b,a,x=(np.asarray(v,dtype=float) for v in (b,a,x))
    if a.shape!=(1,) or not np.isfinite(a[0]) or a[0]==0:
        raise ValueError("only a nonzero scalar FIR denominator is supported")
    if axis not in (-1,0) or b.ndim!=1 or not 1<=len(b)<=16 or x.ndim!=1 or not 1<=len(x)<=256:
        raise ValueError("bounded one-dimensional FIR input required")
    if not np.isfinite(b).all() or not np.isfinite(x).all():
        raise ValueError("nonfinite FIR input")
    if zi is not None:
        zi=np.asarray(zi,dtype=float)
        if zi.shape!=(len(b)-1,) or not np.isfinite(zi).all():
            raise ValueError("wrong length or nonfinite FIR state")
    return _upstream_lfilter(b,a,x,axis=axis,zi=zi)

__all__.append("lfilter")
"""
    return files

def overlay(src,sos,base):
    if sha256(base).hexdigest()!="1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362":
        raise ValueError("incorrect compact public base")
    dst=BytesIO(base)
    with ZipFile(dst,"a") as z:
        old=set(z.namelist())
        for n,v in sorted(generate(src,sos).items()):
            n="scipy/signal/"+n
            if n in old:raise ValueError("cannot replace "+n)
            compile(v,n,"exec")
            i=ZipInfo(n,(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16
            z.writestr(i,v,compress_type=ZIP_STORED)
    return dst.getvalue()

if __name__=="__main__":
    if len(sys.argv)==5:
        src,sos,base,out=map(Path,sys.argv[1:])
        b=overlay(src,sos,base.read_bytes())
        with out.open("xb") as f:f.write(b)
        print(sha256(b).hexdigest(),len(b),out.name)
    else:
        src,sos,out=map(Path,sys.argv[1:])
        out.mkdir(parents=True)
        for n,b in generate(src,sos).items():
            compile(b,n,"exec");(out/n).write_bytes(b)
            print(sha256(b).hexdigest(),n)
