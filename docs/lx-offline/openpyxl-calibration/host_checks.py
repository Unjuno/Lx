"""Known calibration families and restricted-format refusals on host only."""
from fractions import Fraction
import json
import math
from pathlib import Path
from random import Random
import runpy

ROOT = Path(__file__).resolve().parent
fx = runpy.run_path(str(ROOT/"fixtures.py"))
lx = runpy.run_path(str(ROOT/"probe.py"))
ref = runpy.run_path(str(ROOT/"oracle.py"))
columns = fx["HEADER"]


def check(ok,label):
    if not ok:
        raise ValueError(label)


def fit_cases():
    rng = Random(33616)
    cases = readings = 0
    for k in range(1,17):
        names = [(f"S{j}", j) for j in range(1,1+(k%4)+1)]
        data = []
        targets = {}
        for label,j in names:
            x = [i-k for i in range(5+k)]
            errors = [Fraction(rng.randint(-6,6),8) for _ in x]
            y = [j - Fraction(3,8)*i + e for i,e in zip(x,errors,strict=True)]
            targets[label] = ref["exact_fit"](x,y)
            data.extend((label,i,float(v),True) for i,v in zip(x,y,strict=True))
        rng.shuffle(data)
        payload=fx["make"](data,shared=bool(k%2))
        xlsx, excluded, output = lx["report"]([payload])
        check(excluded==0,"should use every row")
        for label,n,a,b,v,r2 in output:
            check(all(math.isclose(float(i),float(j),rel_tol=1e-12,abs_tol=1e-12)
                      for i,j in zip((n,a,b,v,r2),targets[label],strict=True)),label)
        cases+=len(names)
        readings+=len(data)
    return {"worksheets":16,"independent_fits":cases,"readings":readings}


def refusals():
    probes = (
        [("A",1,2,1)], [("A",1,"2",True)], [("A","1",2,True)], [("A",1,2,"TRUE")],
        [("bad id",1,2,True)], [("A",10**7,2,True)], [("A",1,10**7,True)],
        [("A",1,2,False)], [("A",1,2,True),("A",2,3,True)],
        [("A",1,1,True),("A",1,2,True),("A",1,3,True)],
        [("A",1,1,True),("A",2,1,True),("A",3,1,True)],
    )
    count=0
    for rows in probes:
        try:
            lx["report"]([fx["make"](rows)])
        except ValueError:
            count+=1
        else:
            raise AssertionError("invalid fixture admitted")
    return count


if __name__ == "__main__":
    print(json.dumps(dict(**fit_cases(),refused=refusals()),sort_keys=True))
