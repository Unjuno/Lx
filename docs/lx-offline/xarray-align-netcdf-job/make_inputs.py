"""Create synthetic source files with independent native Unidata libnetcdf."""
from argparse import ArgumentParser
from pathlib import Path
from make_fixture import FILL,create

LEFT=([40,10,30],[20,0,30],[[4,FILL,12],[1,3,FILL],[8,FILL,-5]])
RIGHT=([20,40,10],[0,40,20],[[6,9,1],[7,11,4],[FILL,5,99]])

if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("left",type=Path)
    p.add_argument("right",type=Path)
    a=p.parse_args()
    create(a.left,*LEFT)
    create(a.right,*RIGHT,compress=False)
