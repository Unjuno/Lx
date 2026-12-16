"""Emit the original SciPy right-censored ECDF functions from pinned sources."""
import ast
from hashlib import sha256
from pathlib import Path
import sys

PINS={
    "_survival.py": "8011ac1e89e1814c408a4ed6c3be42f9d7a8cea9b0758e913147a7ffa2749b22",
    "_censored_data.py": "417f0b6c7bf24d896cbd900f388a934c81f60238382c17150d42092c2728bd94",
    "_common.py": "e11a974f4e0a9e9d42a0e26e48157a532fd799c9ad56bd1b22601b4a4fd51e54"
}

def checked(src,name):
    b=(src/name).read_bytes()
    if sha256(b).hexdigest()!=PINS[name]:
        raise ValueError("upstream source SHA-256 mismatch: "+name)
    return b

def generate(src):
    source=checked(src,"_survival.py").decode()
    lines=source.splitlines(keepends=True)
    tree=ast.parse(source)
    names=["EmpiricalDistributionFunction","ECDFResult","_iv_CensoredData",
           "ecdf","_ecdf_uncensored","_ecdf_right_censored"]
    header="""from dataclasses import dataclass, field
from typing import Literal
import warnings
import numpy as np
from scipy import special
from scipy._lib._array_api import xp_capabilities
from ._censored_data import CensoredData
from ._common import ConfidenceInterval
from . import _lx_step as interpolate

"""
    spans=[]
    for name in names:
        node=next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==name)
        first=min([node.lineno]+[d.lineno for d in node.decorator_list])
        spans.append("".join(lines[first-1:node.end_lineno]))
    step="""import numpy as np

def interp1d(x,y,*,kind,assume_sorted):
    if kind!="previous" or assume_sorted is not True or x.ndim!=1 or len(x)!=len(y):
        raise ValueError("this adapter supports only the SciPy ECDF previous step")
    def evaluate(v):
        a=np.asarray(v)
        i=np.searchsorted(x,a,side="right")-1
        return np.where(np.isnan(a),np.nan,y[np.clip(i,0,len(y)-1)])
    return evaluate
"""
    return {"__init__.py":b"from ._censored_data import CensoredData\nfrom ._survival import ecdf\n__all__=['CensoredData','ecdf']\n",
            "_survival.py":(header+"\n\n".join(spans)).encode(),"_lx_step.py":step.encode(),
            "_censored_data.py":checked(src,"_censored_data.py"),"_common.py":checked(src,"_common.py")}

if __name__=="__main__":
    src,out=map(Path,sys.argv[1:])
    out.mkdir(parents=True)
    for name,b in generate(src).items():
        compile(b,name,"exec")
        (out/name).write_bytes(b)
        print(sha256(b).hexdigest(),name)
