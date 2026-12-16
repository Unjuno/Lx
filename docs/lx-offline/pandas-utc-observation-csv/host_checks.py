"""Native host tests against independent stdlib results."""
from copy import deepcopy
import csv
from datetime import datetime, timedelta, timezone
from io import StringIO
import json
from pathlib import Path
import random

from job import analyze
from oracle import audit

ROOT=Path(__file__).resolve().parent
RAW=(ROOT/"observations.csv").read_bytes()
HEADER=["timestamp","sensor","value_milli","verified"]


def make(rows):
    s=StringIO(newline="")
    w=csv.writer(s)
    w.writerow(HEADER)
    w.writerows(rows)
    return s.getvalue().encode("ascii")


def main():
    r=random.Random(604)
    ref=analyze(RAW)
    expected=audit(ref,RAW)
    n_rows=n_groups=rejects=0
    for i in range(32):
        n=64 if i==0 else r.randint(1,64)
        rows=[]
        for j in range(n):
            d=datetime(2024,2,28,23,tzinfo=timezone.utc)+timedelta(seconds=r.randrange(4*3600))
            rows.append((d.strftime("%Y-%m-%dT%H:%M:%SZ"),"Sensor-"+str(r.randrange(4)),
                         r.choice(["",0,-1,1,-1000000,1000000,r.randrange(-10000,10000)]),
                         r.choice(["","true","false"])))
        raw=make(rows)
        got=audit(analyze(raw),raw)
        n_rows+=got["rows"]
        n_groups+=got["groups"]
    # Sweep exact hourly boundaries on a leap day and across UTC New Year references.
    times=[datetime(2024,2,29,tzinfo=timezone.utc),datetime(2027,1,1,tzinfo=timezone.utc)]
    for t in times:
        rows=[((t+timedelta(seconds=i)).strftime("%Y-%m-%dT%H:%M:%SZ"),"S1",0,"false")
              for i in (-3601,-3600,-1,0,1,3599,3600)]
        raw=make(rows)
        audit(analyze(raw),raw)
    bad=[RAW.replace(b"S2,2000",b"S2,1000001"),RAW.replace(b"S2,2000",b"S2,NaN"),
         RAW.replace(b"S2,2000",b"S2,=1+2"),RAW.replace(b"S2,2000",b"S2,01"),
         RAW.replace(b"S2,2000",b"S2,1e3"),RAW.replace(b"S2,2000",b"-S2,2000"),
         RAW.replace(b"S2,2000",b"S2,2000,add"),RAW.replace(b"S2,2000",b"S2"),
         RAW.replace(b"true",b"True"),RAW.replace(b"T01:00:00Z",b"T01:00:60Z"),
         RAW.replace(b"T01:00:00Z",b"T24:00:00Z"),RAW.replace(b"2026-12-15",b"2026-02-29"),
         RAW.replace(b"00:00:00Z",b"00:00:00+01:00"),RAW.replace(b"timestamp",b"sensor"),
         RAW+b"\n",RAW.replace(b'"S2"',b'"S2'),RAW+b"\x00",RAW+b" " *8192,
         make([["2026-12-01T00:00:00Z","S1",1,"true"]]*65),
         make([["2026-12-01T00:00:00Z","S"+str(i),1,"false"] for i in range(17)])]
    for x in bad:
        try:
            analyze(x)
        except (ValueError,csv.Error):
            rejects+=1
        else:
            raise AssertionError(x[:100])
    for k,i,v in (("valid",0,True),("mean",0,0),("total",3,0),("verified_false",0,0),
                  ("verified_missing",4,True),("bucket",0,"2026-12-15T22:00:00Z"),("sensor",0,"S2")):
        tampered=deepcopy(ref)
        tampered["groups"][i][k]=v
        try:
            audit(tampered,RAW)
        except ValueError:
            rejects+=1
        else:
            raise AssertionError(k)
    print(json.dumps(dict(reference=ref,audit=expected,generated_csv=32,generated_rows=n_rows,
                          generated_groups=n_groups,calendar_edge_sets=2,rejects=rejects),sort_keys=True))


if __name__=="__main__":
    main()
