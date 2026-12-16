"""Recover original SciPy SOS frequency response for explicit grids."""
import ast
from pathlib import Path
from hashlib import sha256
import sys
from io import BytesIO
from zipfile import ZipFile, ZipInfo, ZIP_STORED

PINS={
 "_filter_design.py":"2d946cf853acffcbf791f4bea1ad72e69defc7647b01d391fe13e0a40bc5efd0",
 "_polyutils.py":"d929f5727aa538268e2716478af4f98acfae5bda3f8a0ffea67bbf4071a6aedb",
 "_arraytools.py":"9379076e5f51cdcaacc9fb4861214966f2452f8ce570c007c9a4455241713976",
}

def extract(src,name,wanted):
    b=(src/name).read_bytes()
    if sha256(b).hexdigest()!=PINS[name]:raise ValueError("wrong upstream source: "+name)
    s=b.decode()
    lines=s.splitlines(keepends=True)
    nodes={n.name:n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
    return "\n\n".join("".join(lines[min([nodes[k].lineno]+[d.lineno for d in nodes[k].decorator_list])-1:nodes[k].end_lineno]) for k in wanted)

def generate(src):
    filt="""import operator
from math import pi
import numpy as np
from scipy._lib._array_api import array_namespace, xp_default_dtype, xp_size
import scipy._external.array_api_extra as xpx
from ._arraytools import _validate_fs
from . import _polyutils as _pu

"""
    poly="""import scipy._external.array_api_extra as xpx
from scipy._lib._array_api import xp_default_dtype, xp_promote

"""
    init="""\"""LX's explicitly gridded, stable SOS frequency-response surface.\"""
from functools import wraps
import numpy as np
from ._filter_design import freqz_sos as _upstream_freqz_sos

@wraps(_upstream_freqz_sos)
def freqz_sos(sos, worN, *, fs):
    s=np.asarray(sos,dtype=float)
    f=np.asarray(worN,dtype=float)
    if s.ndim!=2 or s.shape[1]!=6 or not 1<=len(s)<=16 or not np.all(np.isfinite(s)):
        raise ValueError("invalid bounded SOS coefficient matrix")
    if f.ndim!=1 or not 1<=len(f)<=64 or not np.all(np.isfinite(f)):
        raise ValueError("explicit finite frequency grid required")
    if not np.isfinite(fs) or not fs>0 or np.any(f<0) or np.any(f>fs/2):
        raise ValueError("frequencies must be within Nyquist band")
    a1,a2=s[:,4],s[:,5]
    if np.any(s[:,3]!=1) or np.any(np.abs(a2)>=1) or np.any(1+a1+a2<=0) or np.any(1-a1+a2<=0):
        raise ValueError("only stable monic real sections are admitted")
    return _upstream_freqz_sos(s,worN=f,fs=fs)

__all__=["freqz_sos"]
"""
    return {"__init__.py":init.encode(),
            "_filter_design.py":(filt+extract(src,"_filter_design.py",["_is_int_type","_real_dtype_for_complex","freqz","_validate_sos","freqz_sos"])).encode(),
            "_polyutils.py":(poly+extract(src,"_polyutils.py",["npp_polyval"])).encode(),
            "_arraytools.py":("import numpy as np\n\n"+extract(src,"_arraytools.py",["_validate_fs"])).encode()}

def overlay(base,src):
    if sha256(base).hexdigest()!="1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362":
        raise ValueError("public compact base SHA-256 mismatch")
    output=BytesIO(base)
    with ZipFile(output,"a") as z:
        old=set(z.namelist())
        for name,b in sorted(generate(src).items()):
            name="scipy/signal/"+name
            if name in old:raise ValueError("cannot replace existing "+name)
            compile(b,name,"exec")
            info=ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,b,compress_type=ZIP_STORED)
    return output.getvalue()

if __name__=="__main__":
    if len(sys.argv)==4:
        src,base,out=map(Path,sys.argv[1:])
        b=overlay(base.read_bytes(),src)
        with out.open("xb") as f:f.write(b)
        print(sha256(b).hexdigest(),len(b),out.name)
    else:
        src,dest=map(Path,sys.argv[1:])
        dest.mkdir(parents=True)
        for name,b in generate(src).items():
            compile(b,name,"exec");(dest/name).write_bytes(b)
            print(sha256(b).hexdigest(),name)
