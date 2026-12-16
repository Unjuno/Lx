"""Compare independent outer-join semantics on generated and adversarial CSVs."""
import csv
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from io import StringIO
import json
from pathlib import Path
import random

from job import analyze
from oracle import audit

ROOT=Path(__file__).resolve().parent
LEFT=(ROOT/"left.csv").read_bytes()
RIGHT=(ROOT/"right.csv").read_bytes()
H=["timestamp","sensor","value_milli","verified"]


def make(rows):
    buf=StringIO(newline="")
    w=csv.writer(buf)
    w.writerow(H)
    w.writerows(rows)
    return buf.getvalue().encode("ascii")


def main():
    randomizer=random.Random(154)
    reference=analyze(LEFT,RIGHT)
    baseline=audit(reference,LEFT,RIGHT)
    n=joins=rejects=ties=0
    for z in range(32):
        origin=datetime(2024,2,28,23,59,58,tzinfo=timezone.utc) if z%2 else (
            datetime(2026,12,31,23,59,58,tzinfo=timezone.utc))
        keys=[((origin+timedelta(seconds=i)).strftime("%Y-%m-%dT%H:%M:%SZ"),"S"+str(s))
              for i in range(8) for s in range(2)]
        a,b=[make([(*k,randomizer.choice(["",-1000000,0,1000000]),
                    randomizer.choice(["","true","false"]))
                   for k in randomizer.sample(keys,randomizer.randrange(1,17))]) for _ in range(2)]
        for x,y in ((a,b),(b,a)):
            q=audit(analyze(x,y),x,y)
            joins+=1
            n+=q["keys"]
            ties+=q["counts"]["presence"]["both"]
    bad=[LEFT+LEFT.splitlines()[1]+b"\n",
         RIGHT+RIGHT.splitlines()[2]+b"\n",
         LEFT+b"\n",LEFT.replace(b"23:59:59Z",b"23:59:60Z"),
         LEFT.replace(b"2026-12-16T",b"2026-02-29T"),
         LEFT.replace(b"23:59:59Z",b"23:59:59+01:00"),
         LEFT.replace(b"0,false",b"=2+2,false"),LEFT.replace(b"0,false",b"0,True"),
         LEFT.replace(b",S1,",b",000,"),
         make([["2026-12-01T00:00:00Z","S"+str(i),i,"true"] for i in range(16)])]
    for raw in bad:
        try:
            analyze(raw,RIGHT)
        except (ValueError,csv.Error):
            rejects+=1
        else:
            raise AssertionError("bad CSV accepted")
    for i,j,v in ((0,0,"2026-12-15T23:59:59Z"),(2,3,False),(2,5,None),(2,7,0),
                  (2,9,False),(3,5,100),(4,2,"right_only"),(7,2,"left_only"),(8,3,0)):
        altered=deepcopy(reference)
        altered["rows"][i][j]=v
        try:
            audit(altered,LEFT,RIGHT)
        except ValueError:
            rejects+=1
        else:
            raise AssertionError((i,j))
    print(json.dumps(dict(generated_joins=joins,generated_keys=n,generated_shared_keys=ties,
                          audit=baseline,rejects=rejects,reference=reference),sort_keys=True))


if __name__=="__main__":
    main()
