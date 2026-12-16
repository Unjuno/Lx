"""Independent UTC-grid verifier using calendar seconds, stdlib CSV, dictionaries, and Fraction."""
import calendar
import csv
from datetime import datetime,timezone
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
import sys

FIELDS="start sensor coverage left_rows right_rows exact_pairs observed_keys left_valid right_valid resolved_count value_missing value_conflicts verified_true verified_false verified_missing verified_conflicts total mean".split()
TYPES=["UTC interval start","string","string",*["int64"]*13,"nullable int64","nullable float64"]


def second(stamp):
    return calendar.timegm(datetime.strptime(stamp,"%Y-%m-%dT%H:%M:%SZ").timetuple())


def table(raw):
    found={}
    for row in csv.DictReader(StringIO(raw.decode("ascii"),newline="")):
        key=(second(row["timestamp"]),row["sensor"])
        if key in found:
            raise ValueError("oracle: duplicate row")
        raw_v=row["value_milli"]
        found[key]=(None if raw_v=="" else int(raw_v),
                    {"":None,"false":False,"true":True}[row["verified"]])
    return found


def wanted(left,right,req):
    q=json.loads(req)
    start,stop,width=second(q["start"]),second(q["stop"]),q["seconds"]
    names=sorted(q["sensors"])
    grid={(s,name):[] for s in range(start,stop,width) for name in names}
    x,y=table(left),table(right)
    for key in set(x)|set(y):
        t,name=key
        if not start<=t<stop or name not in names:
            raise ValueError("oracle: outside grid")
        grid[t//width*width,name].append((key in x,key in y,x.get(key,(None,None)),y.get(key,(None,None))))
    rows=[]
    for (tick,name),observations in grid.items():
        presence=[sum(row[i] for row in observations) for i in (0,1)]
        l,r=presence
        shared=sum(a and b for a,b,_,_ in observations)
        source={(True,True):"both",(True,False):"left_only",(False,True):"right_only",(False,False):"none"}[bool(l),bool(r)]
        count=[sum(v[i][0] is not None for v in observations) for i in (2,3)]
        values=[]
        absent=conflict=f_true=f_false=f_absent=f_conflict=0
        for _,_,l_values,r_values in observations:
            a,b=l_values[0],r_values[0]
            if a is None and b is None:
                absent+=1
            elif a is not None and b is not None and a!=b:
                conflict+=1
            else:
                values.append(b if a is None else a)
            f,g=l_values[1],r_values[1]
            if f is None and g is None:
                f_absent+=1
            elif f is not None and g is not None and f is not g:
                f_conflict+=1
            elif (g if f is None else f) is True:
                f_true+=1
            else:
                f_false+=1
        stamp=datetime.fromtimestamp(tick,tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        s=sum(values) if values else None
        avg=Fraction(s,len(values)) if values else None
        rows.append([stamp,name,source,l,r,shared,len(observations),*count,len(values),
                     absent,conflict,f_true,f_false,f_absent,f_conflict,s,avg])
    return dict(schema=1,columns=FIELDS,types=TYPES,value_unit="milli-units",request=q,rows=rows,
                sha256=[sha256(v).hexdigest() for v in (left,right,req)])


def need(ok,why):
    if not ok:
        raise ValueError(why)


def audit(got,left,right,req):
    expected=wanted(left,right,req)
    need(type(got) is dict and set(got)==set(expected),"record shape")
    for k in got.keys()-{"rows"}:
        need(json.dumps(got[k],sort_keys=True)==json.dumps(expected[k],sort_keys=True),k)
    need(type(got["rows"]) is list and len(got["rows"])==len(expected["rows"]),"grid length")
    for i,(a,b) in enumerate(zip(got["rows"],expected["rows"])):
        need(type(a) is list and len(a)==len(b),"row length")
        for j,(x,y) in enumerate(zip(a[:-1],b[:-1])):
            need(type(x) is type(y) and x==y,f"typed interval {i}:{j}")
        x,y=a[-1],b[-1]
        need(x is None if y is None else type(x) is float and math.isfinite(x) and
             abs(x-float(y))<=math.ulp(float(y)),"nullable mean")
    r=expected["rows"]
    return dict(interval_sensor_rows=len(r),observations_left=sum(x[3] for x in r),
                observations_right=sum(x[4] for x in r),exact_pairs=sum(x[5] for x in r),
                distinct_observed_keys=sum(x[6] for x in r),empty_intervals=sum(x[2]=="none" for x in r),
                observed_missing_or_conflict_intervals=sum(x[6]>0 and x[9]==0 for x in r),
                value_conflicts=sum(x[11] for x in r),quality_conflicts=sum(x[15] for x in r),
                resolved_zero_totals=sum(x[16]==0 for x in r))


if __name__=="__main__":
    base=Path(__file__).resolve().parent
    files=list(map(Path,sys.argv[1:])) or [base/n for n in ("left.csv","right.csv","request.json")]
    print(json.dumps(audit(json.load(sys.stdin),*(f.read_bytes() for f in files)),sort_keys=True))
