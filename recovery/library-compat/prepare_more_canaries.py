"""Reproducible additional library behavior probes for the bounded L1 candidate."""
import argparse
import json
from pathlib import Path
from prepare_canaries import HERE, wheels
from prepare_directory import prepare, encode_directory

BASE = {'numpy':'2.5.4', 'scipy':'1.18.1', 'networkx':'3.7', 'svgwrite':'1.4.3', 'pillow':'13.0.0'}
# Each case verifies a specific operation, not the whole distribution or API.
CASES = [
 ('geographiclib','geographiclib','from geographiclib.geodesic import Geodesic\nassert abs(Geodesic.WGS84.Inverse(0,0,0,1)["s12"]-111319.49079327357)<1e-6'),
 ('colorspacious','colorspacious','import numpy as np\nfrom colorspacious import cspace_convert\nx=np.array([0.2,0.4,0.6]); lab=cspace_convert(x,"sRGB1","CIELab"); assert np.allclose(cspace_convert(lab,"CIELab","sRGB1"),x,atol=1e-10)'),
 ('svgpathtools','svgpathtools','from svgpathtools import parse_path\np=parse_path("M 0,0 L 3,4"); assert abs(p.length()-5)<1e-10 and p.point(0.5)==1.5+2j'),
 ('numpy-financial','numpy_financial','import numpy_financial as f\nassert abs(f.npv(0.1,[-100,110]))<1e-10 and abs(f.pmt(0,10,100)+10)<1e-10'),
 ('pyformlang','pyformlang','from pyformlang.finite_automaton import DeterministicFiniteAutomaton\na=DeterministicFiniteAutomaton(); a.add_start_state(0); a.add_final_state(1); a.add_transition(0,"x",1); assert a.accepts(["x"]) and not a.accepts(["y"])'),
 ('imageio','imageio','import numpy as np, imageio.v3 as i\na=np.array([[0,255],[64,128]],dtype=np.uint8); b=i.imwrite("<bytes>",a,extension=".png",plugin="pillow"); assert np.array_equal(i.imread(b,extension=".png",plugin="pillow"),a)'),
 ('pygeoif','pygeoif','from pygeoif.geometry import Polygon\np=Polygon([(0,0),(3,0),(3,2),(0,2)]); assert p.bounds==(0,0,3,2) and p.__geo_interface__["type"]=="Polygon"'),
 ('anytree','anytree','from anytree import Node, PreOrderIter\na=Node("a"); b=Node("b",parent=a); Node("c",parent=b); assert [n.name for n in PreOrderIter(a)]==["a","b","c"]'),
 ('pygtrie','pygtrie','from pygtrie import CharTrie\nt=CharTrie(); t["ab"]=1; t["abc"]=2; assert t.longest_prefix("abcd").value==2 and t["ab"]==1'),
 ('json5','json5','import json5\nassert json5.loads("{a: 42, // comment\\n b: [1,2,],}")=={"a":42,"b":[1,2]}'),
 ('xmltodict','xmltodict','import xmltodict as x\na={"root":{"value":"42"}}; assert x.parse(x.unparse(a))==a'),
 ('marshmallow','marshmallow','from marshmallow import Schema,fields,ValidationError\nclass S(Schema):\n x=fields.Integer(required=True)\nassert S().load({"x":"42"})=={"x":42}\ntry: S().load({})\nexcept ValidationError: pass\nelse: raise AssertionError("missing required field accepted")'),
 ('pycparser','pycparser','from pycparser import c_parser,c_ast\na=c_parser.CParser().parse("int f(int x) { return x+1; }"); assert isinstance(a.ext[0],c_ast.FuncDef) and a.ext[0].decl.name=="f"'),
 ('sqlparse','sqlparse','import sqlparse\na=sqlparse.parse("SELECT 1; SELECT 2;"); assert len(a)==2 and all(s.get_type()=="SELECT" for s in a)'),
 ('cachetools','cachetools','from cachetools import LRUCache\nc=LRUCache(2);c["a"]=1;c["b"]=2;assert c["a"]==1;c["c"]=3;assert "b" not in c and c["a"]==1'),
 ('boltons','boltons','from boltons.iterutils import chunked\nassert chunked(range(5),2)==[[0,1],[2,3],[4]]'),
 ('unidecode','unidecode','from unidecode import unidecode\nassert unidecode("café") == "cafe"'),
 ('tqdm','tqdm','from tqdm import tqdm\nassert sum(tqdm(range(5),disable=True))==10'),
 ('tomli-w','tomli_w','import tomllib,tomli_w\na={"group":{"count":42,"names":["a","b"]}};assert tomllib.loads(tomli_w.dumps(a))==a'),
 ('webcolors','webcolors','import webcolors as w\nassert w.name_to_hex("red")=="#ff0000" and w.hex_to_rgb("#0000ff")== (0,0,255)'),
]

def generate(wheel_dir, out, download):
    lock=HERE/'more-wheel-lock.json'
    available=wheels(wheel_dir,download,lock)
    versions={r['name']:r['version'] for r in json.loads(lock.read_text())}
    out.mkdir()
    cases=[]; rejected=[]
    for name,module,body in CASES:
        path=out/(name+'.lxdir')
        try:
            m=prepare([name+'=='+versions[name]],available,path,BASE)
        except (ValueError, KeyError) as e:
            rejected.append({'name':name,'version':versions[name],'status':'preparation_rejected','reason':str(e)});continue
        code=f'import {module} as _lx_probe\nassert _lx_probe.__file__.startswith("/lx-deps/")\n'+body+f'\nprint({name+" ok"!r})'
        (out/(name+'-plan.json')).write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')
        cases.append({'name':name,'code':code,'directory':path.name,'bundles':[],'expected_stdout':name+' ok\n','bytes':m['bytes'],'sha256':m['directory_dependency_id']})
    (out/'fixture.lxdir').write_bytes(encode_directory({'demo/__init__.py':b'VALUE=42\n','demo/data.dat':b'42\n'}))
    (out/'directory-cases.json').write_text(json.dumps(cases,indent=2)+'\n')
    (out/'preparation-screen.json').write_text(json.dumps(rejected,indent=2)+'\n')
    print(json.dumps({'prepared':len(cases),'rejected':rejected},ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--wheel-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--download',action='store_true')
    a=p.parse_args();generate(a.wheel_dir,a.output,a.download)
