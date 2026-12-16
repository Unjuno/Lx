"""Native host paired tests plus workbook mutations with a recomputed envelope SHA."""
from base64 import b64encode
import csv
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from hashlib import sha256
from io import BytesIO,StringIO
import json
from pathlib import Path
import random
from zipfile import ZipFile,ZIP_STORED
import zlib

from job import report
from oracle import audit,recover,dictionary

D=Path(__file__).resolve().parent
A,B=[(D/n).read_bytes() for n in ("left.csv","right.csv")]
Z=dictionary(D/"dictionary.txt")


def make(values):
    out=StringIO(newline="")
    w=csv.writer(out)
    w.writerow(["timestamp","sensor","value_milli","verified"])
    w.writerows(values)
    return out.getvalue().encode("ascii")


def edit(envelope,before,after):
    raw=recover(envelope,Z)
    out=BytesIO()
    with ZipFile(BytesIO(raw)) as old, ZipFile(out,"w",compression=ZIP_STORED) as new:
        for n in old.namelist():
            body=old.read(n)
            if n=="xl/worksheets/sheet1.xml":
                if body.count(before)!=1:
                    raise ValueError("mutator marker")
                body=body.replace(before,after)
            new.writestr(n,body)
    patched=out.getvalue()
    c=zlib.compressobj(9,zdict=Z)
    packed=c.compress(patched)+c.flush()
    return dict(envelope,xlsx_bytes=len(patched),xlsx_sha256=sha256(patched).hexdigest(),
                payload=b64encode(packed).decode("ascii"))


if __name__=="__main__":
    baseline=report(A,B,Z)
    original=audit(baseline,A,B,Z)
    r=random.Random(3018)
    cells=rows=errors=0
    max_bytes=0
    for i in range(24):
        base=datetime(2024,2,28,23,59,58,tzinfo=timezone.utc) if i%2 else (
            datetime(2026,12,31,23,59,58,tzinfo=timezone.utc))
        keys=[((base+timedelta(seconds=k)).strftime("%Y-%m-%dT%H:%M:%SZ"),"ThermoSite"+str(s))
              for k in range(8) for s in range(2)]
        a,b=[make([(*k,r.choice(["",0,999999,-1000000,83]),r.choice(["","false","true"]))
                   for k in r.sample(keys,16 if i==0 else r.randint(1,16))]) for _ in range(2)]
        e=report(a,b,Z)
        measure=audit(e,a,b,Z)
        cells+=measure["populated_cells"]
        rows+=measure["workbook_rows"]
        n=len(json.dumps(e,sort_keys=True,separators=(",",":")).encode())+1
        max_bytes=max(max_bytes,n)
        if n>4000:
            raise ValueError("host output >4000")
    bads=[
        edit(baseline,b'<c r="I2" t="b"><v>0</v></c>',b'<c r="I2" t="n"><v>0</v></c>'),
        edit(baseline,b'<c r="I2" t="b"><v>0</v></c>',b'<c r="I2" t="b"><v>1</v></c>'),
        edit(baseline,b'<c r="F4" t="n"><v>0</v></c>',b''),
        edit(baseline,b'<c r="F4" t="n"><v>0</v></c>',b'<c r="F4" t="b"><v>0</v></c>'),
        edit(baseline,b'<c r="F4" t="n"><v>0</v></c>',b'<c r="F4" t="n"><f>0</f><v>0</v></c>'),
        edit(baseline,b'<t>2026-12-15T23:59:58Z</t>',b'<t>2026-12-15T23:59:59Z</t>'),
        edit(baseline,b'<c r="I4" t="b"><v>1</v></c>',b'<c r="I4" t="b"><v>1</v></c><c r="J4" t="b"><v>1</v></c>'),
        dict(baseline,source_sha256=["0"*64,"0"*64]),
        dict(baseline,xlsx_sha256="0"*64),
    ]
    for e in bads:
        try:
            audit(e,A,B,Z)
        except ValueError:
            errors+=1
        else:
            raise AssertionError("mutant accepted")
    print(json.dumps(dict(fixture=original,generated_workbooks=24,generated_rows=rows,
                          generated_cells=cells,max_envelope=max_bytes,rejects=errors),sort_keys=True))
