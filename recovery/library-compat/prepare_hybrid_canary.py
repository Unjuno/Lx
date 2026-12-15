"""Reproduce a seven-wheel mixed-mount acceptance probe with reviewed pins."""
import argparse
import json
from pathlib import Path
from prepare_canaries import HERE, wheels
from prepare_directory import prepare as directory, encode_directory
from prepare_hybrid import prepare

REQUIREMENTS=["periodictable","pyparsing","geographiclib","numpy-financial","anytree","sqlparse","pycparser"]
CODE="""import periodictable as p, pyparsing, geographiclib, numpy_financial, anytree, sqlparse, pycparser
import numpy as np
from geographiclib.geodesic import Geodesic
from pycparser import c_parser
assert p.__file__.startswith('/lx-deps/')
mods=[pyparsing,geographiclib,numpy_financial,anytree,sqlparse,pycparser]
assert all(m.__file__.startswith('/work/dependency-') for m in mods)
assert len({m.__file__.split('.zip/')[0] for m in mods})==2
assert p.Cu.xray.sftable.shape[1]>100
assert np.isfinite(p.Cu.xray.scattering_factors(energy=8.0)).all()
assert pyparsing.Word(pyparsing.nums).parse_string('42',parse_all=True)[0]=='42'
assert abs(Geodesic.WGS84.Inverse(0,0,0,1)['s12']-111319.49079327357)<1e-6
assert abs(numpy_financial.npv(.1,[-100,110]))<1e-10
a=anytree.Node('a'); anytree.Node('b',parent=a)
assert [n.name for n in anytree.PreOrderIter(a)]==['a','b']
assert sqlparse.parse('SELECT 1')[0].get_type()=='SELECT'
assert c_parser.CParser().parse('int x;').ext[0].name=='x'
print('hybrid-seven ok')
"""

def generate(wheel_dir,out,download):
    available=wheels(wheel_dir,download,HERE/"hybrid-wheel-lock.json")
    out.mkdir()
    base={"numpy":"2.5.4"}
    # Same closure cannot fit the old single directory profile.
    try:directory(REQUIREMENTS,available,out/"single.lxdir",base)
    except ValueError as e:
        if str(e) not in ("directory file count","directory container capacity","directory node count"):raise
        rejected=str(e)
    else:raise AssertionError("unexpected single-directory fit")
    plan=prepare(REQUIREMENTS,available,out/"mixed",base,["periodictable"])
    repeated=prepare(list(reversed(REQUIREMENTS)),list(reversed(available)),out/"repeat",base,["periodictable"])
    assert plan==repeated
    assert len(plan["bundles"])==3
    assert sum(r["expanded_bytes"] for r in plan["bundles"])>2*1024*1024
    for r in plan["bundles"]:
        assert (out/"mixed"/r["filename"]).read_bytes()==(out/"repeat"/r["filename"]).read_bytes()
    d=next(r for r in plan["bundles"] if r["format"]=="directory")
    z=[r for r in plan["bundles"] if r["format"]=="zip"]
    cases=[{"name":"hybrid-seven","code":CODE,"directory":"mixed/"+d["filename"],
            "bundles":["mixed/"+r["filename"] for r in z],"expected_stdout":"hybrid-seven ok\n","bytes":d["bytes"],"sha256":d["dataset_id"]}]
    (out/"fixture.lxdir").write_bytes(encode_directory({"demo/__init__.py":b"VALUE=42\n","demo/data.dat":b"42\n"}))
    (out/"directory-cases.json").write_text(json.dumps(cases,indent=2)+"\n")
    evidence={"single_directory_rejection":rejected,"deterministic":True,"plan":plan}
    (out/"preparation-evidence.json").write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n")
    print([(r["format"],r["bytes"],r["expanded_bytes"],r["files"]) for r in plan["bundles"]],rejected)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wheel-dir",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--download",action="store_true")
    a=p.parse_args();generate(a.wheel_dir,a.output,a.download)
