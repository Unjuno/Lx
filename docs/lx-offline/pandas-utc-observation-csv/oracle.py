"""Independent typed verification using stdlib csv, datetime, and exact rational arithmetic."""
import csv
from datetime import datetime,timezone
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
import sys


def expected(raw):
    reader=csv.DictReader(StringIO(raw.decode("ascii"),newline=""))
    if reader.fieldnames!=["timestamp","sensor","value_milli","verified"]:
        raise ValueError("CSV input schema")
    cases={}
    rows=0
    for r in reader:
        dt=datetime.strptime(r["timestamp"],"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        hour=dt.replace(minute=0,second=0).strftime("%Y-%m-%dT%H:%M:%SZ")
        case=cases.setdefault((hour,r["sensor"]),([],[]))
        case[0].append(int(r["value_milli"]) if r["value_milli"] else None)
        case[1].append({"":None,"true":True,"false":False}[r["verified"]])
        rows+=1
    groups=[]
    for (hour,sensor),(values,flags) in sorted(cases.items()):
        present=[v for v in values if v is not None]
        n=len(present)
        s=sum(present) if present else None
        groups.append(dict(bucket=hour,sensor=sensor,observations=len(values),valid=n,missing=len(values)-n,
                           min=min(present) if present else None,max=max(present) if present else None,
                           total=s,mean=Fraction(s,n) if present else None,
                           verified_true=sum(x is True for x in flags),
                           verified_false=sum(x is False for x in flags),
                           verified_missing=sum(x is None for x in flags)))
    types={k:"int64" for k in ("observations","valid","missing","verified_true","verified_false","verified_missing")}
    types.update({k:"nullable int64" for k in ("min","max","total")})
    types.update(mean="nullable float64",bucket="UTC hour",sensor="string")
    return dict(rows=rows,groups=groups,types=types,input_types={"sensor":"string","timestamp":"UTC timestamp",
            "value_milli":"Int64","verified":"boolean"},value_unit="milli-units",source_sha256=sha256(raw).hexdigest())


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def audit(got,raw):
    win=expected(raw)
    need(type(got) is dict and set(win)==set(got),"shape")
    for k in got.keys()-{"groups"}:
        need(json.dumps(got[k],sort_keys=True)==json.dumps(win[k],sort_keys=True),"field "+k)
    need(type(got["groups"]) is list and len(got["groups"])==len(win["groups"]),"bucket count")
    for gx,wx in zip(got["groups"],win["groups"]):
        need(type(gx) is dict and set(gx)==set(wx),"bucket shape")
        for k in wx.keys()-{"mean"}:
            need(type(gx[k]) is type(wx[k]) and gx[k]==wx[k],"typed bucket "+k)
        num=gx["mean"]
        check=wx["mean"]
        need(num is None if check is None else type(num) is float and math.isfinite(num) and
             abs(num-float(check))<=math.ulp(float(check)),"typed mean")
    return dict(rows=win["rows"],groups=len(win["groups"]),
                all_missing=sum(g["valid"]==0 for g in win["groups"]),
                zero_sums=sum(g["total"]==0 for g in win["groups"]),
                exact_means=[None if g["mean"] is None else str(g["mean"]) for g in win["groups"]],
                quality_missing=sum(g["verified_missing"] for g in win["groups"]))


if __name__=="__main__":
    path=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).resolve().parent/"observations.csv"
    print(json.dumps(audit(json.load(sys.stdin),path.read_bytes()),sort_keys=True))
