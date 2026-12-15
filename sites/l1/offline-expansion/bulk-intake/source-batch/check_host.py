"""Host smoke tests; use one fresh process for each exact source ZIP."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CASES = {
    "cachetools": ("cachetools", """
c=module.LRUCache(maxsize=2)
c["a"]=1;c["b"]=2
assert c["a"]==1
c["c"]=3
assert set(c)=={"a","c"}
"""),
    "cycler": ("cycler", """
values=list(module.cycler(color=["b","r"])*module.cycler(mark=["x","o"]))
assert values==[{"color":"b","mark":"x"},{"color":"b","mark":"o"},{"color":"r","mark":"x"},{"color":"r","mark":"o"}]
"""),
    "typing-extensions": ("typing_extensions", """
alias=module.TypeAliasType("Index",int)
assert alias.__value__ is int and alias.__name__=="Index"
"""),
    "lazy-loader": ("lazy_loader", """
m=module.load("fractions")
assert m.Fraction(1,3)+m.Fraction(2,3)==1
"""),
    "click": ("click", """
from click.testing import CliRunner
@module.command()
@module.option("--count",type=module.IntRange(1,5),required=True)
def check(count):
    module.echo(str(count*2))
runner=CliRunner()
a=runner.invoke(check,["--count","4"])
b=runner.invoke(check,["--count","9"])
assert a.exit_code==0 and a.output.strip()=="8" and b.exit_code==2
"""),
    "tqdm": ("tqdm", """
assert list(module.tqdm(range(5),disable=True))==list(range(5))
"""),
}
BOOT = """import importlib,sys
artifact, name=sys.argv[1:3]
sys.path.insert(0,artifact)
module=importlib.import_module(name)
assert module.__file__.startswith(artifact+"/"), module.__file__
"""
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archives",type=Path)
    args=p.parse_args()
    pins=json.loads((HERE/"source-preparation.json").read_text())
    results=[]
    for row in pins:
        name=row["name"]; z=(args.archives/(name+".zip")).resolve()
        check=hashlib.sha256(z.read_bytes()).hexdigest()==row["zip_sha256"]
        if check:
            module,test=CASES[name]
            r=subprocess.run([sys.executable,"-I","-B","-c",BOOT+test,str(z),module],
                             capture_output=True, text=True, timeout=15)
            results.append({"name":name,"zip_sha256":row["zip_sha256"],
                            "exit_code":r.returncode,"status":"pass" if r.returncode==0 else "fail",
                            "failure":r.stderr.splitlines()[-1:] if r.returncode else []})
        else:
            results.append({"name":name,"status":"rejected_sha256"})
    print(json.dumps({"scope":"isolated host subprocesses, no WASI or hosted execution; installed host transitive dependencies are not certified","python":sys.version.split()[0],"results":results},sort_keys=True,indent=2))
    return 0 if all(row["status"]=="pass" for row in results) else 1

if __name__=="__main__":
    raise SystemExit(main())
