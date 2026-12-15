"""Generate reproducible local L1/WASI wheel acceptance cases from pinned official wheels.

Network is opt-in and limited to the checked-in release URLs. Does not install,
import, execute downloaded wheels or contact L1; use verify_wasi.mjs afterward.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import urllib.request

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "dispatch"))
from resolve_wheels import prepare

# One small behavior assertion per job, so import cost does not accidentally
# exhaust the existing fuel budget. Paths must prove the added ZIP was used.
CASES = [
    ("six", ["six"], "import six\nassert six.__file__.startswith('/work/dependency-')\nassert six.ensure_text(b'abc')=='abc'\nprint('six ok')"),
    ("decorator", ["decorator"], "import decorator\nassert decorator.__file__.startswith('/work/dependency-')\n@decorator.decorator\ndef twice(f,*a,**kw): return 2*f(*a,**kw)\n@twice\ndef f(x): return x+1\nassert f(4)==10\nprint('decorator ok')"),
    ("iniconfig", ["iniconfig"], "import iniconfig\nassert iniconfig.__file__.startswith('/work/dependency-')\nc=iniconfig.IniConfig('test.ini',data='[a]\\nx=42\\n')\nassert c['a']['x']=='42'\nprint('iniconfig ok')"),
    ("more-itertools", ["more-itertools"], "import more_itertools as m\nassert m.__file__.startswith('/work/dependency-')\nassert list(m.chunked(range(5),2))==[[0,1],[2,3],[4]]\nprint('more-itertools ok')"),
    ("attrs", ["attrs"], "import attrs\nassert attrs.__file__.startswith('/work/dependency-')\n@attrs.define\nclass P:\n x:int\nassert attrs.asdict(P(42))=={'x':42}\nprint('attrs ok')"),
    ("toolz", ["toolz"], "import toolz\nassert toolz.__file__.startswith('/work/dependency-')\nassert toolz.pipe([1,2,3],sum,lambda x:x*7)==42\nprint('toolz ok')"),
    ("packaging", ["packaging"], "import packaging\nassert packaging.__file__.startswith('/work/dependency-')\nfrom packaging.version import Version\nfrom packaging.specifiers import SpecifierSet\nassert Version('2.5.4') in SpecifierSet('>=2,<3')\nprint('packaging ok')"),
    ("pyparsing", ["pyparsing"], "import pyparsing as pp\nassert pp.__file__.startswith('/work/dependency-')\nr=pp.Word(pp.nums).parse_string('42',parse_all=True)\nassert r.as_list()==['42']\nprint('pyparsing ok')"),
    ("simpy", ["simpy"], "import simpy\nassert simpy.__file__.startswith('/work/dependency-')\ne=simpy.Environment(); out=[]\ndef proc():\n yield e.timeout(2);out.append(e.now)\ne.process(proc());e.run();assert out==[2]\nprint('simpy ok')"),
    ("pydot", ["pydot"], "import pydot,pyparsing\nassert pydot.__file__.startswith('/work/dependency-') and pyparsing.__file__.startswith('/work/dependency-')\ng=pydot.graph_from_dot_data('digraph G { a -> b; }')[0]\nassert g.get_edges()[0].get_destination()=='b'\nprint('pydot ok')"),
    ("quantities", ["quantities"], "import quantities as q\nassert q.__file__.startswith('/work/dependency-')\nx=(2*q.km).rescale(q.m)\nassert float(x.magnitude)==2000\nprint('quantities ok')"),
    ("tomlkit", ["tomlkit"], "import tomlkit\nassert tomlkit.__file__.startswith('/work/dependency-')\nd=tomlkit.parse('[a]\\nx=42\\n')\nassert d['a']['x']==42\nprint('tomlkit ok')"),
    ("typing-extensions", ["typing-extensions"], "import typing_extensions as t\nassert t.__file__.startswith('/work/dependency-')\nassert t.get_origin(t.Annotated[int,'a']) is t.Annotated\nprint('typing-extensions ok')"),
    ("patsy", ["patsy"], "import patsy\nassert patsy.__file__.startswith('/work/dependency-')\nm=patsy.dmatrix('1+x',{'x':[1.,2.,3.]})\nassert m.shape==(3,2) and float(m[2,1])==3\nprint('patsy ok')"),
    ("emcee", ["emcee"], "import emcee,numpy as np\nassert emcee.__file__.startswith('/work/dependency-')\nnp.random.seed(4); rng=np.random.default_rng(4)\ns=emcee.EnsembleSampler(6,2,lambda x:float(-.5*np.dot(x,x)))\ns.run_mcmc(rng.normal(size=(6,2)),4,progress=False)\nassert s.get_chain().shape==(4,6,2)\nprint('emcee ok')"),
]
LARK = ("lark-resources", ["lark"], "import lark\nfrom importlib.metadata import version\nassert lark.__file__.startswith('/work/dependency-') and version('lark')=='1.3.1'\np=lark.Lark('start: INT\\n%import common.INT',parser='lalr',cache=False)\nassert p.parse('42').children[0].value=='42'\nprint('lark-resources ok')")
MIXED = ("multi-zip", ["lark", "pyparsing", "toolz", "more-itertools", "attrs", "packaging", "typing-extensions", "decorator", "six", "tomlkit"],
         "import lark,pyparsing,toolz,more_itertools,attrs,packaging,typing_extensions,decorator,six,tomlkit\nfor m in (lark,pyparsing,toolz,more_itertools,attrs,packaging,typing_extensions,decorator,six,tomlkit): assert m.__file__.startswith('/work/dependency-')\nassert len({m.__file__.split('.zip/')[0] for m in (lark,pyparsing,toolz,more_itertools,attrs,packaging,typing_extensions,decorator,six,tomlkit)})>=2\nprint('multi-zip ok')")

def wheels(folder, download, lock_path=None):
    pins=json.loads((lock_path or HERE/"wheel-lock.json").read_text())
    result=[]
    folder.mkdir(exist_ok=True)
    for item in pins:
        p=folder/item["filename"]
        if not p.exists():
            if not download:
                raise ValueError("missing pinned wheel: "+p.name)
            if not item["url"].startswith("https://files.pythonhosted.org/packages/"):
                raise ValueError("unexpected source URL")
            with urllib.request.urlopen(item["url"],timeout=20) as f:
                if not f.geturl().startswith("https://files.pythonhosted.org/packages/"):
                    raise ValueError("unexpected download redirect")
                data=f.read(item["bytes"]+1)
            if len(data)!=item["bytes"] or hashlib.sha256(data).hexdigest()!=item["sha256"]:
                raise ValueError("wheel hash mismatch: "+p.name)
            with p.open("xb") as f:
                f.write(data)
        data=p.read_bytes()
        if len(data)!=item["bytes"] or hashlib.sha256(data).hexdigest()!=item["sha256"]:
            raise ValueError("wheel hash mismatch: "+p.name)
        result.append((item["sha256"],p))
    return result

def generate(folder, out, download):
    available=wheels(folder,download)
    out.mkdir()
    groups={"v68":[],"resources":[]}
    for profile, scenarios in (("v68",CASES),("resources",CASES+[LARK,MIXED])):
        for name,requirements,code in scenarios:
            target=out/(profile+"-"+name)
            plan=prepare(requirements,available,target,{"numpy":"2.5.4"},profile)
            paths=[str((target/b["filename"]).relative_to(out)) for b in plan["bundles"]]
            groups[profile].append({"name":name,"code":code,"bundles":paths,"expected_stdout":name+" ok\n"})
    # Legacy dataset route must still work; the candidate may additionally load ZIPs.
    dataset = {"name":"legacy-dataset", "code":"with open('/work/dataset.bin','rb') as f: assert f.read()==b'21'\nprint('legacy-dataset ok')", "dataset":"21", "expected_stdout":"legacy-dataset ok\n"}
    for profile in groups:
        groups[profile].append(dataset)
    for name, data, code in [("patsy", "1,2,3", "import patsy\nwith open('/work/dataset.bin') as f: x=[float(v) for v in f.read().split(',')]\nm=patsy.dmatrix('1+x',{'x':x})\nassert m.shape==(3,2) and float(m[2,1])==3\nprint('dataset-patsy ok')"), ("lark-resources", "42", "import lark\nwith open('/work/dataset.bin') as f: data=f.read()\np=lark.Lark('start: INT\\n%import common.INT',parser='lalr',cache=False)\nassert p.parse(data).children[0].value=='42'\nprint('dataset-lark-resources ok')")]:
        original=next(x for x in groups['resources'] if x['name']==name)
        groups['resources'].append({**original, 'name':'dataset-'+name, 'code':code, 'dataset':data, 'expected_stdout':'dataset-'+name+' ok\n'})
    # Existing public numerical references, with the original source hashes.
    ref=json.loads((HERE.parent/"performance/l1-v68-reference.json").read_text())
    for name, r in ref["workloads"].items():
        for repeat in range(3):
            for profile in groups:
                groups[profile].append({"name":name+"-"+str(repeat+1),"code":r["source"]})
    # Resource profile must NOT be treated as usable on v68.
    lark=next(x for x in groups["resources"] if x["name"]=="lark-resources")
    groups["v68"].append({**lark,"name":"resource-rejected-on-v68","expected_error":"bundle_file_type"})
    for profile,cases in groups.items():
        (out/(profile+"-cases.json")).write_text(json.dumps(cases,indent=2)+"\n")
    print({k:len(v) for k,v in groups.items()})

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wheel-dir",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--download",action="store_true")
    a=p.parse_args()
    generate(a.wheel_dir,a.output,a.download)
