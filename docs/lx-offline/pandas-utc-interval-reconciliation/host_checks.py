"""Independent parity over sizes, epochs, sparse coverage, and edited results."""
from copy import deepcopy
import csv
from datetime import datetime,timedelta,timezone
from io import StringIO
import json
from pathlib import Path
import random

from job import analyze,HEAD
from oracle import audit

D=Path(__file__).resolve().parent
RAW=tuple((D/n).read_bytes() for n in ("left.csv","right.csv","request.json"))


def fixture(rows):
    out=StringIO(newline="")
    w=csv.writer(out)
    w.writerow(HEAD.decode("ascii").split(","))
    w.writerows(rows)
    return out.getvalue().encode("ascii")


def tag(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


if __name__=="__main__":
    result=analyze(*RAW)
    base=audit(result,*RAW)
    rng=random.Random(1252)
    labels=["S3","S1","S2","S4"]
    n=empty=cases=rejects=0
    for i in range(48):
        epoch=(datetime(2024,2,29,tzinfo=timezone.utc) if i%2 else
               datetime(2026,12,31,23,tzinfo=timezone.utc))
        step=(60,300,900,3600)[i%4]
        names=labels[:rng.randint(1,4)]
        window_n=16//len(names) if i==1 else rng.randint(1,16//len(names))
        end=epoch+timedelta(seconds=step*window_n)
        keys=[(epoch+timedelta(seconds=j*step+sec),sensor) for j in range(window_n)
              for sec in (0,1,step-1) for sensor in names]
        x,y=[fixture([[tag(t),s,rng.choice(["",0,-1000000,1000000,13]),rng.choice(["","false","true"])]
                     for t,s in rng.sample(keys,0 if i<2 else rng.randrange(len(keys)+1))])
             for k in range(2)]
        q=json.dumps(dict(start=tag(epoch),stop=tag(end),seconds=step,sensors=names)).encode()
        u=audit(analyze(x,y,q),x,y,q)
        n+=u["interval_sensor_rows"]
        empty+=u["empty_intervals"]
        cases+=1
    q=json.loads(RAW[2])
    bad=[(RAW[0],RAW[1],json.dumps({**q,"seconds":True}).encode()),
         (RAW[0],RAW[1],json.dumps({**q,"seconds":7}).encode()),
         (RAW[0],RAW[1],json.dumps({**q,"sensors":["S1","S1"]}).encode()),
         (RAW[0],RAW[1],json.dumps({**q,"sensors":["S1"]}).encode()),
         (RAW[0],RAW[1],json.dumps({**q,"start":"2026-12-15T23:50:01Z"}).encode()),
         (RAW[0],RAW[1],json.dumps({**q,"stop":"2026-12-16T03:00:00Z"}).encode()),
         (RAW[0],RAW[1],json.dumps({**q,"start":q["stop"]}).encode()),
         (RAW[0]+RAW[0].splitlines()[1]+b"\n",RAW[1],RAW[2]),
         (RAW[0],RAW[1].replace(b"00:10:30",b"00:15:00"),RAW[2]),
         (RAW[0].replace(b"23:54:59",b"23:49:59"),RAW[1],RAW[2]),
         (RAW[0].replace(b"1000,true",b"1000,FALSE"),RAW[1],RAW[2])]
    for values in bad:
        try:
            analyze(*values)
        except (ValueError,csv.Error):
            rejects+=1
        else:
            raise AssertionError("input not refused")
    for i,j,v in ((1,3,1),(1,2,"left_only"),(1,16,0),(7,7,1),(7,17,0.0),
                  (2,5,2),(2,11,0),(0,15,0),(0,16,False),(0,17,0),(0,4,True)):
        altered=deepcopy(result)
        altered["rows"][i][j]=v
        try:
            audit(altered,*RAW)
        except ValueError:
            rejects+=1
        else:
            raise AssertionError((i,j))
    print(json.dumps(dict(audit=base,generated_cases=cases,generated_grid_rows=n,
                          generated_empty_rows=empty,rejects=rejects,reference=result),sort_keys=True))
