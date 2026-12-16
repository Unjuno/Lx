"""Bounded typed classifier-data QA: genuine SciPy ARFF parser + explicit exporter."""
from base64 import b64decode,b64encode
from hashlib import sha256
from io import StringIO
import json,re
from zipfile import ZipFile
import numpy as np
import stream_arff as upstream

HEADER=[b"@relation instrument_validation",b"@attribute split {probe,train}",
        b"@attribute label {fault,nominal,calibration}",b"@attribute reading numeric",b"@data"]
OUT_HEADER=["@relation instrument_validation_summary","@attribute split {probe,train}",
        "@attribute label {fault,nominal,calibration}","@attribute rows numeric",
        "@attribute valid numeric","@attribute missing numeric","@attribute total numeric",
        "@attribute squared_total numeric","@data"]
VALUE=re.compile(rb"-?(?:0|[1-9][0-9]{0,6})")

def require(ok,msg):
    if not ok:raise ValueError(msg)

def precheck(raw):
    require(0<len(raw)<=8192 and raw.endswith(b"\n") and not b"\r" in raw,"ARFF input size and framing")
    lines=raw.split(b"\n")[:-1]
    require(lines[:5]==HEADER and 1<=len(lines)-5<=256,"exact header/row count")
    for line in lines[5:]:
        require(0<len(line)<=64,"row bound")
        v=line.split(b',')
        require(len(v)==3 and v[0] in {b"probe",b"train"} and v[1] in {b"fault",b"nominal",b"calibration",b"?"}
                and (v[2]==b"?" or (VALUE.fullmatch(v[2]) and abs(int(v[2]))<=1000000)),"typed input row")

def process(raw):
    precheck(raw)
    a,meta=upstream.loadarff(StringIO(raw.decode("ascii")))
    require(meta.name=="instrument_validation" and meta.names()==["split","label","reading"] and
            meta["split"]==("nominal",("probe","train")) and meta["label"]==("nominal",("fault","nominal","calibration")) and
            meta["reading"]==("numeric",None) and a["reading"].dtype==np.dtype("float64"),"upstream metadata/types")
    out=OUT_HEADER.copy()
    for s in meta['split'][1]:
        for lab in (*meta['label'][1],"?"):
            records=a[(a["split"]==s.encode("ascii"))&(a["label"]==lab.encode("ascii"))]["reading"]
            real=records[~np.isnan(records)].astype(np.int64)
            valid=len(real); n=len(records)
            total=str(real.sum(dtype=np.int64)) if valid else "?"
            squared=str((real*real).sum(dtype=np.int64)) if valid else "?"
            out.append(f"{s},{lab},{n},{valid},{n-valid},{total},{squared}")
    b=("\n".join(out)+"\n").encode("ascii")
    again,meta2=upstream.loadarff(StringIO(b.decode("ascii")))
    require(meta2.name=="instrument_validation_summary" and meta2["split"]==meta["split"] and meta2["label"]==meta["label"]
            and meta2.types()==["nominal","nominal","numeric","numeric","numeric","numeric","numeric"] and len(again)==8,"upstream output readback")
    return dict(input_sha256=sha256(raw).hexdigest(),arff_sha256=sha256(b).hexdigest(),arff_base64=b64encode(b).decode("ascii"))

def run(path):
    with ZipFile(path) as z,z.open("source.txt") as f:
        raw=b64decode(f.read(10924),validate=True)
        require(not f.read(1),"project transfer")
    out=json.dumps(process(raw),sort_keys=True,separators=(",",":"))
    require(len(out.encode("ascii"))+1<=4000,"ordinary output envelope")
    print(out)
if __name__=="__main__":run("/work/project.zip")
