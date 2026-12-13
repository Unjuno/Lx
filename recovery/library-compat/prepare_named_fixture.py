"""Generate the immutable multi-input project fixture for local tests."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

FILES={
"main.py":"import patsy\nfrom helper import values\nx=values('x');y=values('y')\nm=patsy.dmatrix('1+x',{'x':x})\nassert m.shape==(3,2) and y==[4,5,6]\nprint(int(m[-1,1]+y[-1]))\n",
"helper.py":"def values(name):\n with open('/work/input-'+name+'.bin') as f:return [int(v) for v in f.read().split(',')]\n",
}

if __name__=="__main__":
    p=argparse.ArgumentParser(description="Generate the immutable local multi-input project fixture.")
    p.add_argument("output",type=Path);a=p.parse_args()
    with ZipFile(a.output,"x") as z:
        for name,content in FILES.items():
            z.writestr(ZipInfo(name),content,compress_type=ZIP_DEFLATED)
