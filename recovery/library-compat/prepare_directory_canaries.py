"""Prepare official wheel directory tests and one matching ZIP dependency."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from prepare_canaries import HERE, wheels
from prepare_directory import prepare, encode_directory
from resolve_wheels import prepare as prepare_zip

CASES=[
 ("textdistance",["textdistance"],"import textdistance as t\nfrom pathlib import Path\nassert t.__file__.startswith('/lx-deps/')\nassert (Path(t.__file__).parent/'libraries.json').is_file()\nassert t.levenshtein('kitten','sitting')==3\nprint('textdistance ok')"),
 ("periodictable",["periodictable"],"import periodictable as p, numpy as np, pyparsing\nassert p.__file__.startswith('/lx-deps/') and pyparsing.__file__.startswith('/work/dependency-')\nassert p.H.number==1 and 63<p.Cu.mass<64\ns=p.Cu.xray.sftable\nassert s.shape[0]==3 and s.shape[1]>100\nf1,f2=p.Cu.xray.scattering_factors(energy=8.0)\nassert np.isfinite(f1) and np.isfinite(f2)\nprint('periodictable ok')"),
 ("cma",["cma"],"import cma,numpy as np\nassert cma.__file__.startswith('/lx-deps/')\nes=cma.CMAEvolutionStrategy([1.,2.],.5,{'seed':4,'verbose':-9,'verb_log':0,'popsize':4})\nfor i in range(3):\n xs=es.ask();es.tell(xs,[float(np.dot(x,x)) for x in xs])\nassert es.countiter==3 and np.isfinite(es.result.fbest)\nprint('cma ok')"),
 ("pygad",["pygad"],"import pygad,cloudpickle,numpy as np\nassert pygad.__file__.startswith('/lx-deps/') and cloudpickle.__file__.startswith('/lx-deps/')\ndef fit(ga,sol,index): return float(1/(1+np.dot(sol,sol)))\ng=pygad.GA(num_generations=2,num_parents_mating=2,fitness_func=fit,sol_per_pop=4,num_genes=2,random_seed=4,suppress_warnings=True)\ng.run();assert g.generations_completed==2 and np.isfinite(g.best_solution()[1])\nprint('pygad ok')"),
 ("cloudpickle",["cloudpickle"],"import cloudpickle\nassert cloudpickle.__file__.startswith('/lx-deps/')\nraw=cloudpickle.dumps(lambda x:x+1)\nassert isinstance(raw,bytes) and len(raw)>0\nprint('cloudpickle ok')"),
 ("importlib-resources",["importlib-resources"],"import importlib_resources as r\nassert r.__file__.startswith('/lx-deps/')\nassert r.files('importlib_resources').joinpath('__init__.py').read_text().strip()\nprint('importlib-resources ok')"),
]
def generate(wheel_dir,out,download):
    available=wheels(wheel_dir,download,HERE/"directory-wheel-lock.json")
    out.mkdir()
    base={"numpy":"2.5.4","scipy":"1.18.1","matplotlib":"3.11.2"}
    pyparsing=[x for x in available if Path(x[1]).name.startswith("pyparsing-")]
    plan=prepare_zip(["pyparsing==3.2.5"],pyparsing,out/"pyparsing",base,"resources")
    zips=[str((out/"pyparsing"/b["filename"]).relative_to(out)) for b in plan["bundles"]]
    other=[x for x in available if x not in pyparsing]
    cases=[]
    for name,req,code in CASES:
        path=out/(name+".lxdir")
        provided={**base,"pyparsing":"3.2.5"} if name=="periodictable" else base
        m=prepare(req,other,path,provided)
        (out/(name+"-plan.json")).write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
        cases.append({"name":name,"code":code,"directory":path.name,
                      "bundles":zips if name=="periodictable" else [],
                      "expected_stdout":name+" ok\n","bytes":m["bytes"],"sha256":m["directory_dependency_id"]})
    fixture=encode_directory({"demo/__init__.py":b"VALUE=42\n","demo/data.dat":b"42\n"})
    (out/"fixture.lxdir").write_bytes(fixture)
    (out/"directory-cases.json").write_text(json.dumps(cases,indent=2)+"\n")
    print([(c["name"],c["bytes"]) for c in cases])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wheel-dir",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--download",action="store_true")
    a=p.parse_args();generate(a.wheel_dir,a.output,a.download)
