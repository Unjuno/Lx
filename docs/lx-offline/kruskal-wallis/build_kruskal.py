"""Derive an authentic, bounded Kruskal–Wallis source profile from SciPy."""
import ast
from hashlib import sha256
from pathlib import Path
import sys
from io import BytesIO
from zipfile import ZipFile, ZipInfo, ZIP_STORED

PINS={"_stats_py.py":"bfd5ab202427ec19ad39a7d985b8fe3a5b283718ae1adec0bd8fc42f605e5988",
      "_axis_nan_policy.py":"599cbc8896fb05a4743c31e55f1f587682d5a42614d1199aea55c9754e990437",
      "_array_api.py":"b34bce82c4fe526779956d8d7f6b0a2c073018de826af7079790c12c9a87d8a5"}

def source(src,name):
    b=(src/name).read_bytes()
    if sha256(b).hexdigest()!=PINS[name]:raise ValueError("upstream source SHA mismatch "+name)
    return b

def span(s,n):
    return "".join(s.splitlines(keepends=True)[min([n.lineno]+[d.lineno for d in getattr(n,"decorator_list",[])])-1:n.end_lineno])

def generate(src):
    stats=source(src,"_stats_py.py").decode()
    arr=source(src,"_array_api.py").decode()
    elems={n.name:n for n in ast.parse(stats).body if isinstance(n,(ast.ClassDef,ast.FunctionDef))}
    out="""import itertools
import numpy as np
from collections import namedtuple
from scipy import special
import scipy._external.array_api_extra as xpx
from scipy._lib._array_api import (array_namespace, xp_capabilities, xp_promote, xp_size,
                                  xp_result_type, is_jax, is_marray, is_cupy, is_numpy)
from ._axis_nan_policy import _axis_nan_policy_factory

"""
    c=next(n for n in ast.parse(arr).body if isinstance(n,ast.FunctionDef) and n.name=="_count_nonmasked")
    out+=span(arr,c)+"\n"
    result=next(n for n in ast.parse(stats).body if isinstance(n,ast.Assign) and any(
        isinstance(t,ast.Name) and t.id=="KruskalResult" for t in n.targets))
    out+=span(stats,result)+"\n"
    out+="\n".join(span(stats,elems[k]) for k in ["_order_ranks","_rankdata","_SimpleChi2","_get_pvalue","kruskal"])
    return {"__init__.py":b"from ._stats_py import kruskal\n__all__=['kruskal']\n",
            "_stats_py.py":out.encode(),"_axis_nan_policy.py":source(src,"_axis_nan_policy.py")}

def overlay(base,source):
    if sha256(base).hexdigest()!="1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362":
        raise ValueError("incorrect compact public base ZIP")
    out=BytesIO(base)
    with ZipFile(out,"a") as z:
        old=set(z.namelist())
        for name,b in sorted(generate(source).items()):
            name="scipy/stats/"+name
            if name in old:raise ValueError("cannot replace "+name)
            compile(b,name,"exec")
            info=ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,b,compress_type=ZIP_STORED)
    return out.getvalue()

if __name__=="__main__":
    if len(sys.argv)==4:
        src,base,out=map(Path,sys.argv[1:])
        b=overlay(base.read_bytes(),src)
        with out.open("xb") as f:f.write(b)
        print(sha256(b).hexdigest(),len(b),out.name)
    else:
        src,out=map(Path,sys.argv[1:])
        out.mkdir(parents=True)
        for n,b in generate(src).items():
            compile(b,n,"exec");(out/n).write_bytes(b)
            print(sha256(b).hexdigest(),n)
