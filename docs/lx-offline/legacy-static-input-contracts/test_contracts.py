"""Offline positive and mutated-source cases; input files are never executed."""
import argparse
import json
from pathlib import Path
from runpy import run_path

# Load only the trusted sibling helper even under python -I.
checker=run_path(str(Path(__file__).resolve().with_name("check_legacy_contract.py")))
bounded,verify=checker["bounded"],checker["verify"]

p=argparse.ArgumentParser()
p.add_argument("legacy_base",type=Path)
p.add_argument("legacy_engineering",type=Path)
p.add_argument("highs",type=Path)
p.add_argument("poisson",type=Path)
p.add_argument("salib",type=Path)
p.add_argument("control",type=Path)
a=p.parse_args()
b,e=bounded(a.legacy_base),bounded(a.legacy_engineering)
sets={
 "highs":(b,bounded(a.highs),[(b"addVar(0,10)",b"addVar(0,hi.kHighsInf)"),
    (b"changeColCost(0,cost)",b"changeColCost(0,0)"),(b"b_ub=[-3]",b"b_ub=[-4]")]),
 "poisson-fem":(e,bounded(a.poisson),[(b"2*np.pi**2",b"4*np.pi**2"),(b"in (3,4,5):",b"in (4,5):")]),
 "salib":(e,bounded(a.salib),[(b"seed=8",b"seed=9"),(b"parallel=False",b"parallel=True")]),
 "control":(e,bounded(a.control),[(b"linspace(0, 5, 101)",b"linspace(0, 5, 100)")]),
}
out={}; rejected=0
for case,(src,port,changes) in sets.items():
    out[case]=verify(case,src,port)
    for original,wrong in changes:
        if original not in port:raise ValueError("mutation did not apply: "+case)
        try:verify(case,src,port.replace(original,wrong,1))
        except ValueError:rejected+=1
        else:raise ValueError("admitted altered input: "+case)
try:verify("highs",b+b"\n",sets["highs"][1])
except ValueError:rejected+=1
else:raise ValueError("admitted changed legacy baseline")
print(json.dumps({"profiles":out,"negative_rejections":rejected},sort_keys=True))
