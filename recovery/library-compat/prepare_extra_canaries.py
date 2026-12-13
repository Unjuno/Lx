"""Prepare extra official-wheel behavior tests, never install or contact a Site."""
import argparse
import json
from pathlib import Path
from prepare_canaries import HERE
from resolve_wheels import prepare
import prepare_canaries as original

CASES = [
 ("munkres", ["munkres"], "import munkres as m\nassert m.__file__.startswith('/work/dependency-')\nx=m.Munkres().compute([[9,2,7],[6,4,3],[5,8,1]])\nassert sum([[9,2,7],[6,4,3],[5,8,1]][i][j] for i,j in x)==9\nprint('munkres ok')"),
 ("hilbertcurve", ["hilbertcurve"], "from hilbertcurve.hilbertcurve import HilbertCurve\nimport hilbertcurve\nassert hilbertcurve.__file__.startswith('/work/dependency-')\nh=HilbertCurve(4,2); assert h.distance_from_point(h.point_from_distance(42))==42\nprint('hilbertcurve ok')"),
 ("pyquaternion", ["pyquaternion"], "import pyquaternion as q,numpy as np\nassert q.__file__.startswith('/work/dependency-')\na=q.Quaternion(axis=[0,0,1],angle=np.pi/2)\nassert np.allclose(a.rotate([1,0,0]),[0,1,0],atol=1e-12)\nprint('pyquaternion ok')"),
 ("multipledispatch", ["multipledispatch"], "import multipledispatch as m\nassert m.__file__.startswith('/work/dependency-')\n@m.dispatch(int,int)\ndef f(a,b):return a+b\n@m.dispatch(str,str)\ndef f(a,b):return a+b\nassert f(20,22)==42 and f('a','b')=='ab'\nprint('multipledispatch ok')"),
 ("pypng", ["pypng"], "import png,io\nassert png.__file__.startswith('/work/dependency-')\nb=io.BytesIO(); png.Writer(2,1,greyscale=True).write(b,[[0,255]])\nw,h,p,m=png.Reader(bytes=b.getvalue()).read()\nassert (w,h)==(2,1) and list(next(iter(p)))==[0,255]\nprint('pypng ok')"),
 ("jsonpatch", ["jsonpatch"], "import jsonpatch,jsonpointer\nassert jsonpatch.__file__.startswith('/work/dependency-') and jsonpointer.__file__.startswith('/work/dependency-')\nr=jsonpatch.apply_patch({'a':[1]},[{'op':'add','path':'/a/-','value':42}]);assert jsonpointer.resolve_pointer(r,'/a/1')==42\nprint('jsonpatch ok')"),
 ("markdown-it-py", ["markdown-it-py"], "import markdown_it,mdurl\nassert markdown_it.__file__.startswith('/work/dependency-') and mdurl.__file__.startswith('/work/dependency-')\nassert markdown_it.MarkdownIt().render('# Hi')=='<h1>Hi</h1>\\n'\nprint('markdown-it-py ok')"),
 ("natsort", ["natsort"], "import natsort\nassert natsort.__file__.startswith('/work/dependency-')\nassert natsort.natsorted(['x10','x2','x1'])==['x1','x2','x10']\nprint('natsort ok')"),
 ("textdistance", ["textdistance"], "import textdistance as t\nassert t.__file__.startswith('/work/dependency-')\nassert t.levenshtein('kitten','sitting')==3\nprint('textdistance ok')"),
 ("asteval", ["asteval"], "import asteval\nassert asteval.__file__.startswith('/work/dependency-')\na=asteval.Interpreter();assert a('sum([10,20,12])')==42\nprint('asteval ok')"),
 ("affine", ["affine"], "import affine as a\nassert a.__file__.startswith('/work/dependency-')\nt=a.Affine.translation(3,4)*a.Affine.scale(2)\nassert t*(1,2)==(5,8) and (~t)*(5,8)==(1,2)\nprint('affine ok')"),
 ("geojson", ["geojson"], "import geojson as g\nassert g.__file__.startswith('/work/dependency-')\nf=g.Feature(geometry=g.Point((1,2)),properties={'v':42});r=g.loads(g.dumps(f));assert r['geometry']['coordinates']==[1,2] and r['properties']['v']==42\nprint('geojson ok')"),
 ("pyDOE3", ["pyDOE3"], "import pyDOE3 as d\nassert d.__file__.startswith('/work/dependency-')\nx=d.fullfact([2,3]);assert x.shape==(6,2)\nprint('pyDOE3 ok')"),
 ("cma", ["cma"], "import cma\nassert cma.__file__.startswith('/work/dependency-')\nes=cma.CMAEvolutionStrategy([1.,2.],0.5,{'seed':4,'verbose':-9,'popsize':4});x=es.ask();assert len(x)==4\nprint('cma ok')"),
 ("periodictable", ["periodictable"], "import periodictable as p\nassert p.__file__.startswith('/work/dependency-')\nassert p.H.number==1\nprint('periodictable ok')"),
 ("SALib", ["SALib"], "import SALib\nprint('SALib ok')"),
 ("pygad", ["pygad"], "import pygad\nprint('pygad ok')"),
]
PRECISION = [
 ("fp32-fp64-complex", "import numpy as np\na=np.array([1,2,3],dtype=np.float32);b=a.astype(np.float64);c=np.array([1+2j,3-1j],dtype=np.complex128);assert a.itemsize==4 and b.itemsize==8 and c.itemsize==16\nassert float(a@a)==14 and float(b@b)==14 and np.vdot(c,c)==15+0j\nprint('fp32-fp64-complex ok')"),
 ("symbolic-exact", "import sympy as s\nx=s.Symbol('x');assert s.diff(x**3,x)==3*x**2 and s.Rational(1,3)+s.Rational(2,3)==1\nprint('symbolic-exact ok')"),
 ("mpmath-80-digit", "import mpmath as m\nm.mp.dps=80\nassert abs(m.sqrt(2)**2-2)<m.mpf('1e-78')\nprint('mpmath-80-digit ok')"),
]
def generate(folder,out,download):
    # Reuse the checked downloader with a separate pinned lock.
    # Keep lock selection explicit: download helper accepts the path below.
    available=original.wheels(folder,download,lock_path=HERE/"extra-wheel-lock.json")
    out.mkdir()
    cases=[]; rejected=[]
    for name,requirements,code in CASES:
        path=out/name
        try:
            # NumPy is base; scipy here is only a version constraint for pyDOE3,
            # not a guarantee its imported submodules exist. Canary detects that.
            plan=prepare(requirements,available,path,{"numpy":"2.5.4","scipy":"1.18.1","matplotlib":"3.11.2"},"resources")
        except (ValueError,KeyError) as e:
            rejected.append({"name":name,"status":"preparation_rejected","reason":str(e)})
            continue
        paths=[str((path/b["filename"]).relative_to(out)) for b in plan["bundles"]]
        cases.append({"name":name,"code":code,"bundles":paths,"expected_stdout":name+" ok\n"})
    cases.extend({"name":name,"code":code,"expected_stdout":name+" ok\n"} for name,code in PRECISION)
    (out/"extra-cases.json").write_text(json.dumps(cases,indent=2)+"\n")
    (out/"preparation-screen.json").write_text(json.dumps(rejected,indent=2)+"\n")
    print({"cases":len(cases),"rejected":rejected})
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wheel-dir",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--download",action="store_true")
    a=p.parse_args();generate(a.wheel_dir,a.output,a.download)
