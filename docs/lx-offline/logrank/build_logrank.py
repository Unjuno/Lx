"""Keep original two-sample log-rank inference with exact upstream source spans."""
import ast
from hashlib import sha256
from pathlib import Path
import sys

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

if __name__=="__main__":
    src,km,out=map(Path,sys.argv[1:])
    out.mkdir(parents=True)
    for n,b in generate(src,km).items():
        compile(b,n,"exec")
        (out/n).write_bytes(b)
        print(sha256(b).hexdigest(),n)
