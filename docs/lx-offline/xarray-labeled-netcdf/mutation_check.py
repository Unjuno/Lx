"""Reject altered typed calibration summaries without launching a guest."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import sys

verify=runpy.run_path(str(Path(__file__).with_name("oracle.py")))["verify"]


def check(original):
    verify(original)
    rejected=0
    changes=(
        ("count",0,False),("count",1,3.0),("hours",0,18),("hours",2,24),
        ("depths",0,20),("mean",0,0.0),("mean",1,3),("mean",2,7.01),
        ("total",0,0),("total",2,15.0),("dtypes",0,"float64"),("dtypes",2,"int64"),
    )
    for name,index,value in changes:
        output=deepcopy(original)
        output["result"][name][index]=value
        try: verify(output)
        except ValueError: rejected+=1
        else: raise AssertionError("tampered typed result")
    for i,j in ((0,0),(1,0),(2,0),(2,2)):
        output=deepcopy(original)
        output["result"]["selected"][i][j]=0.0
        try: verify(output)
        except ValueError: rejected+=1
        else: raise AssertionError("missing temperature accepted as zero")
    return rejected


if __name__=="__main__":
    print(json.dumps(dict(mutations_rejected=check(json.load(sys.stdin)))))
