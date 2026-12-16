"""Independent observation join: stdlib CSV/calendar/dictionary, not pandas."""
import csv
from datetime import datetime,timezone
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys

FIELDS=["timestamp","sensor","presence","left_value","right_value","combined_value","value_status",
        "left_verified","right_verified","combined_verified","verified_status"]
TYPES=["UTC second","string","string","nullable int64","nullable int64","nullable int64","string",
       "nullable boolean","nullable boolean","nullable boolean","string"]


def parse(raw):
    r=csv.DictReader(StringIO(raw.decode("ascii"),newline=""))
    if r.fieldnames!=["timestamp","sensor","value_milli","verified"]:
        raise ValueError("independent exact header")
    entries={}
    for line in r:
        sec=datetime.strptime(line["timestamp"],"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        k=(sec,line["sensor"])
        if k in entries:
            raise ValueError("oracle repeated key")
        v=line["value_milli"]
        entries[k]=(int(v) if v else None,{"true":True,"false":False,"":None}[line["verified"]])
    return entries


def expected(left,right):
    tables=(parse(left),parse(right))
    classes=["missing","left_only","right_only","equal","conflict"]
    counts={"presence":dict.fromkeys(("left_only","right_only","both"),0),
            "value":dict.fromkeys(classes,0),"verified":dict.fromkeys(classes,0)}
    rows=[]
    for when,sensor in sorted(tables[0].keys()|tables[1].keys()):
        k=(when,sensor)
        has=tuple(k in z for z in tables)
        status={(True,True):"both",(True,False):"left_only",(False,True):"right_only"}[has]
        baseline=[when.isoformat().replace("+00:00","Z"),sensor,status]
        counts["presence"][status]+=1
        for i,label in enumerate(("value","verified")):
            a,b=[z.get(k,(None,None))[i] for z in tables]
            present=[v for v in (a,b) if v is not None]
            if len(present)<2:
                code="missing" if not present else "left_only" if a is not None else "right_only"
                chosen=present[0] if present else None
            else:
                code="equal" if present[0]==present[1] else "conflict"
                chosen=present[0] if code=="equal" else None
            counts[label][code]+=1
            baseline.extend([a,b,chosen,code])
        rows.append(baseline)
    return dict(schema=1,inputs={"left_rows":len(tables[0]),"right_rows":len(tables[1]),
                "left_sha256":sha256(left).hexdigest(),"right_sha256":sha256(right).hexdigest()},
                columns=FIELDS,types=TYPES,value_unit="milli-units",rows=rows,counts=counts)


def audit(got,left,right):
    want=expected(left,right)
    if json.dumps(got,sort_keys=True)!=json.dumps(want,sort_keys=True):
        raise ValueError("strict time/typed reconciliation mismatch")
    return dict(keys=len(want["rows"]),rows_left=want["inputs"]["left_rows"],
                rows_right=want["inputs"]["right_rows"],counts=want["counts"])


if __name__=="__main__":
    root=Path(__file__).resolve().parent
    paths=list(map(Path,sys.argv[1:])) or [root/"left.csv",root/"right.csv"]
    if len(paths)!=2:
        raise ValueError("two native CSV inputs required")
    print(json.dumps(audit(json.load(sys.stdin),*(p.read_bytes() for p in paths)),sort_keys=True))
