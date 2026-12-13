"""Create the small immutable two-module project used by verify_general.mjs."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

FILES={
"main.py":"import os,json,sys,patsy\nfrom helper import transform\nwith open('/work/dataset.bin') as f: x=[float(t) for t in f.read().split(',')]\nm=patsy.dmatrix('1+x',{'x':x})\nresult=transform(m,int(sys.argv[1]))\nos.write(int(os.environ['L1_ARTIFACT_FD']),json.dumps(result).encode())\nprint('project ok')\n",
"helper.py":"def transform(m,scale):\n return {'rows':m.shape[0],'last':int(m[-1,1])*scale}\n",
}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path,help="new general-project.zip in generated canary directory")
    a=p.parse_args()
    legacy = {"main.py": "import patsy\nfrom helper import transform\nm=patsy.dmatrix('1+x',{'x':[1.,2.,3.]})\nassert transform(m,2)=={'rows':3,'last':6}\nprint('legacy project ok')\n", "helper.py": FILES["helper.py"]}
    for dest, files in ((a.output, FILES), (a.output.with_name("legacy-project.zip"), legacy)):
        with ZipFile(dest,"x") as z:
            for name,content in sorted(files.items()):
                z.writestr(ZipInfo(name),content,compress_type=ZIP_DEFLATED,compresslevel=9)
