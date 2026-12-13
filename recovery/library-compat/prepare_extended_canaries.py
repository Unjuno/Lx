"""Prepare new scientific and document-data library probes from pinned wheels.

All cases are fixed local synthetic calculations. A failed import is evidence
of a missing dependency, not a reason to patch or impersonate upstream APIs.
"""
import argparse
import json
from pathlib import Path
from prepare_canaries import HERE,wheels
from prepare_directory import prepare,encode_directory

CASES=[
 ("openpyxl",["openpyxl"],"import io,openpyxl,et_xmlfile\nassert openpyxl.__file__.startswith('/lx-deps/') and et_xmlfile.__file__.startswith('/lx-deps/')\nw=openpyxl.Workbook();s=w.active;s.append([1,2]);s.append([3,4]);s['C1']='=SUM(A1:B1)'\nb=io.BytesIO();w.save(b);b.seek(0);r=openpyxl.load_workbook(b,read_only=True);assert r.active['B2'].value==4 and r.active['C1'].value=='=SUM(A1:B1)';r.close()\nprint('openpyxl ok')"),
 ("openpyxl-read",["openpyxl","xlsxwriter"],"import io,openpyxl,et_xmlfile,xlsxwriter\nassert openpyxl.__file__.startswith('/lx-deps/') and et_xmlfile.__file__.startswith('/lx-deps/')\nb=io.BytesIO();w=xlsxwriter.Workbook(b,{'in_memory':True});s=w.add_worksheet();s.write_number('A1',42);s.write_formula('B1','=A1+1',None,43);w.close();b.seek(0)\nr=openpyxl.load_workbook(b,read_only=True,data_only=False);assert r.active['A1'].value==42 and r.active['B1'].value=='=A1+1';r.close()\nprint('openpyxl-read ok')"),
 ("xlsxwriter",["xlsxwriter"],"import io,zipfile,xlsxwriter\nassert xlsxwriter.__file__.startswith('/lx-deps/')\nb=io.BytesIO();w=xlsxwriter.Workbook(b,{'in_memory':True});s=w.add_worksheet();s.write_number('A1',42);s.write_formula('B1','=A1+1',None,43);w.close();b.seek(0)\nwith zipfile.ZipFile(b) as z: assert b'<v>42</v>' in z.read('xl/worksheets/sheet1.xml') and b'<v>43</v>' in z.read('xl/worksheets/sheet1.xml')\nprint('xlsxwriter ok')"),
 ("pypdf",["pypdf"],"import io,pypdf\nassert pypdf.__file__.startswith('/lx-deps/')\nw=pypdf.PdfWriter();w.add_blank_page(width=72,height=144);b=io.BytesIO();w.write(b);b.seek(0);r=pypdf.PdfReader(b);assert len(r.pages)==1 and float(r.pages[0].mediabox.height)==144\nprint('pypdf ok')"),
 ("construct",["construct"],"import construct as c\nassert c.__file__.startswith('/lx-deps/')\ns=c.Struct('x'/c.Int16ul,'y'/c.Float32l);raw=s.build(dict(x=42,y=1.25));r=s.parse(raw);assert r.x==42 and r.y==1.25 and len(raw)==6\nprint('construct ok')"),
 ("fastjsonschema",["fastjsonschema"],"import fastjsonschema as j\nassert j.__file__.startswith('/lx-deps/')\nf=j.compile({'type':'object','required':['x'],'properties':{'x':{'type':'integer','minimum':0}}});assert f({'x':42})=={'x':42}\ntry: f({'x':-1})\nexcept j.JsonSchemaException: pass\nelse: raise AssertionError('invalid accepted')\nprint('fastjsonschema ok')"),
 ("scikit-opt",["scikit-opt"],"import numpy as np,sko\nfrom sko.GA import GA\nassert sko.__file__.startswith('/lx-deps/')\nnp.random.seed(4);g=GA(func=lambda x:float(np.dot(x,x)),n_dim=2,size_pop=8,max_iter=3,lb=[-1,-1],ub=[1,1],precision=0.01);x,y=g.run();assert len(x)==2 and np.isfinite(y).all()\nprint('scikit-opt ok')"),
 ("platypus-opt",["platypus-opt"],"import random,platypus as p\nassert p.__file__.startswith('/lx-deps/')\nrandom.seed(4);q=p.Problem(1,2);q.types[:]=p.Real(-2,2);q.function=lambda x:[x[0]**2,(x[0]-1)**2];a=p.NSGAII(q,population_size=8);a.run(24);assert a.nfe>=24 and len(a.result)>0 and all(s.feasible for s in a.result)\nprint('platypus-opt ok')"),
 ("numdifftools",["numdifftools"],"import numdifftools as n\nassert n.__file__.startswith('/lx-deps/')\nassert abs(float(n.Derivative(lambda x:x*x)(2))-4)<1e-6\nprint('numdifftools ok')"),
 ("scikit-fuzzy",["scikit-fuzzy"],"import numpy as np,skfuzzy as f\nassert f.__file__.startswith('/lx-deps/')\nassert np.allclose(f.trimf(np.array([0,1,2]),[0,1,2]),[0,1,0])\nprint('scikit-fuzzy ok')"),
]

def generate(wheel_dir,out,download):
    available=wheels(wheel_dir,download,HERE/"extended-wheel-lock.json")
    out.mkdir()
    base={"numpy":"2.5.4","scipy":"1.18.1","matplotlib":"3.11.2"}
    cases=[]; rejected=[]
    for name,req,code in CASES:
        path=out/(name+".lxdir")
        try:m=prepare(req,available,path,base)
        except (ValueError,KeyError) as e:
            rejected.append({"name":name,"reason":str(e)});continue
        (out/(name+"-plan.json")).write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
        cases.append({"name":name,"code":code,"directory":path.name,"bundles":[],"expected_stdout":name+" ok\n","bytes":m["bytes"],"sha256":m["directory_dependency_id"]})
    (out/"fixture.lxdir").write_bytes(encode_directory({"demo/__init__.py":b"VALUE=42\n","demo/data.dat":b"42\n"}))
    (out/"directory-cases.json").write_text(json.dumps(cases,indent=2)+"\n")
    (out/"preparation-screen.json").write_text(json.dumps(rejected,indent=2)+"\n")
    print([(c["name"],c["bytes"]) for c in cases],rejected)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--wheel-dir",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--download",action="store_true")
    a=p.parse_args();generate(a.wheel_dir,a.output,a.download)
