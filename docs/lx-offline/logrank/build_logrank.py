"""Keep original two-sample log-rank inference with exact upstream source spans."""
import ast
from hashlib import sha256
from pathlib import Path
import sys
from io import BytesIO
from zipfile import ZIP_STORED, ZipFile, ZipInfo

KM_PIN="41a2dc0fe1a54fd7cfaed426680acc15484286f3e99cd99d4d5cf9c075258943"
STATS_PIN="bfd5ab202427ec19ad39a7d985b8fe3a5b283718ae1adec0bd8fc42f605e5988"

def generate(src, km_path):
    code=km_path.read_bytes()
    if sha256(code).hexdigest()!=KM_PIN:raise ValueError("incorrect Kaplan–Meier source builder")
    scope={}
    exec(compile(code,str(km_path),"exec"),scope)
    generated=scope["generate"](src)

    def selected(source,names):
        lines=source.splitlines(keepends=True)
        nodes={n.name:n for n in ast.parse(source).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        return "\n\n".join("".join(lines[min([nodes[k].lineno]+[d.lineno for d in nodes[k].decorator_list])-1:nodes[k].end_lineno]) for k in names).encode()

    raw=(src/"_stats_py.py").read_bytes()
    if sha256(raw).hexdigest()!=STATS_PIN:raise ValueError("incorrect SciPy stats helper source")
    generated["_stats_py.py"]=(b"from scipy import special\nfrom scipy._lib._array_api import array_namespace\n\n"+
                              selected(raw.decode(),("_SimpleNormal","_get_pvalue")))
    generated["_survival.py"]=(b"from scipy import stats\nfrom . import _stats_py\n"+
                              generated["_survival.py"]+b"\n\n"+
                              selected(scope["checked"](src,"_survival.py").decode(),("LogRankResult","logrank")))
    generated["__init__.py"]=(b"from ._censored_data import CensoredData\nfrom . import _stats_py\n"+
                             b"from ._survival import ecdf, logrank\n__all__=['CensoredData','ecdf','logrank']\n")
    return generated

def overlay(base, src, km):
    if sha256(base).hexdigest()!="1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362":
        raise ValueError("incorrect compact public v38 base")
    stream=BytesIO(base)
    with ZipFile(stream,"a") as z:
        old=set(z.namelist())
        for name,b in sorted(generate(src,km).items()):
            element="scipy/stats/"+name
            if element in old:raise ValueError("cannot replace "+element)
            compile(b,name,"exec")
            info=ZipInfo(element,(1980,1,1,0,0,0));info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,b,compress_type=ZIP_STORED)
    return stream.getvalue()

if __name__=="__main__":
    if len(sys.argv)==5:
        src,km,base,out=map(Path,sys.argv[1:])
        b=overlay(base.read_bytes(),src,km)
        with out.open("xb") as f:f.write(b)
        print(sha256(b).hexdigest(),len(b),out.name)
    else:
        src,km,out=map(Path,sys.argv[1:])
        out.mkdir(parents=True)
        for n,b in generate(src,km).items():
            compile(b,n,"exec")
            (out/n).write_bytes(b)
            print(sha256(b).hexdigest(),n)
