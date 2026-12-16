"""Independent ARFF grammar and exact reference; imports no CSV/SciPy/NumPy."""
from base64 import b64decode
from hashlib import sha256
from pathlib import Path
import json,re,sys

def parse(raw):
    lines=raw.decode("ascii").splitlines()
    assert raw.endswith(b"\n") and len(lines)>=3
    m=re.fullmatch(r'@relation ([a-z_]+)',lines[0]); assert m
    attrs=[]; at=1
    while lines[at].startswith("@attribute "):
        _,name,kind=lines[at].split(maxsplit=2)
        if kind.startswith('{'):
            assert kind.endswith("}")
            attrs.append((name,tuple(kind[1:-1].split(','))))
        else:
            assert kind=="numeric"
            attrs.append((name,None))
        at+=1
    assert lines[at]=="@data"
    results=[]
    for line in lines[at+1:]:
        pieces=line.split(","); assert len(pieces)==len(attrs)
        row=[]
        for part,(_,kind) in zip(pieces,attrs):
            if part=="?":
                row.append(None)
            elif kind is None:
                assert re.fullmatch(r"-?\d+",part)
                row.append(int(part))
            else:
                assert part in kind
                row.append(part)
        results.append(row)
    return m[1],attrs,results

def verify(raw,item):
    produced=b64decode(item["arff_base64"],validate=True)
    assert item["input_sha256"]==sha256(raw).hexdigest() and item["arff_sha256"]==sha256(produced).hexdigest()
    name,attrs,rows=parse(raw)
    name2,attrs2,results=parse(produced)
    assert name=="instrument_validation" and name2==name+"_summary"
    assert attrs==[("split",("probe","train")),("label",("fault","nominal","calibration")),("reading",None)]
    assert attrs2==attrs[:2]+[(n,None) for n in ["rows","valid","missing","total","squared_total"]]
    expected=[]
    for split in attrs[0][1]:
        for key in (*attrs[1][1],None):
            subset=[row[2] for row in rows if row[0]==split and row[1]==key]
            values=[v for v in subset if v is not None]
            expected.append([split,key,len(subset),len(values),len(subset)-len(values),
                             sum(values) if values else None,sum(map(lambda v:v**2,values)) if values else None])
    assert results==expected
    assert sum(x[2] for x in results)==len(rows)
    return dict(output_rows=results,input_rows=len(rows),exact_cells=len(results)*len(attrs2),
                attributes=attrs2,bytes=len(produced),sha256=sha256(produced).hexdigest())

if __name__=="__main__":
    print(json.dumps(verify(Path("input.arff").read_bytes(),json.load(sys.stdin)),sort_keys=True))
