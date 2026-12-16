"""Independent native NetCDF-C + rational duration and raw HDF5 chunk verifier."""
from base64 import b64decode
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import runpy
import struct
import sys
import zlib

D=Path(__file__).resolve().parent
inspect=runpy.run_path(str(D/"native_nc.py"))["inspect"]
SCHEMA="057bb3296189bd90d9203366e37e14e74549f3857d29c453a4831ccc3a1ec780"


def need(ok,why):
    if not ok:raise ValueError(why)


def inflate(packed,length):
    c=zlib.decompressobj()
    b=c.decompress(packed,length+1)
    need(len(b)==length and c.eof and not c.unused_data and not c.unconsumed_tail,"bounded exact zlib")
    return b


def recover(o):
    need(type(o) is dict and o["schema"]=="LX-CF-duration-v1" and o["codec"]=="zlib+base64","result envelope")
    n=o["bytes"]
    need(type(n) is int and 0<n<=32768 and type(o["file"]) is str and len(o["file"])<4000,"result cap")
    raw=inflate(b64decode(o["file"],validate=True),n)
    need(sha256(raw).hexdigest()==o["file_sha256"],"complete file hash")
    return raw


def reference(native,q):
    cols=native["station"]["values"]
    bounds=native["time_bounds"]["values"]
    values=native["temperature"]["values"]
    attrs=native["temperature"]["attrs"]
    fill=int(attrs["_FillValue"])
    scale=Fraction.from_float(attrs["scale_factor"])
    offset=Fraction.from_float(attrs["add_offset"])
    coverage=[]
    exact=[]
    for start,end in q["windows"]:
        lens=[]
        result=[]
        for station in q["stations"]:
            i=cols.index(station)
            weight=0
            total=Fraction(0)
            for j,(lower,upper) in enumerate(zip(bounds[::2],bounds[1::2])):
                amount=max(0,min(end,upper)-max(start,lower))
                raw=values[j*len(cols)+i]
                if amount and raw!=fill:
                    weight+=amount
                    total+=amount*(raw*scale+offset)
            lens.append(weight)
            result.append(total/weight if weight and
                          weight*1000000>=(end-start)*q["minimum_coverage_ppm"] else None)
        coverage.append(lens);exact.append(result)
    return coverage,exact


def audit(out,raw_input,request,schema):
    need(sha256(schema).hexdigest()==SCHEMA,"verified output schema record")
    q=json.loads(request)
    native=inspect(raw_input)
    need(native["temperature"]["type"]==3 and native["temperature"]["filters"]==[1,1,4]
         and native["temperature"]["attrs"]=={"units":"degree_Celsius","_FillValue":-32768.0,
                    "scale_factor":0.25,"add_offset":-40.0},"genuine packed compression/CF")
    need(native["time"]["attrs"]=={"units":"seconds since 2020-01-01 00:00:00",
                                   "calendar":"proleptic_gregorian","bounds":"time_bounds"},
         "independent CF time coordinate")
    cov,exact=reference(native,q)
    want=[[float(v) if v is not None else None for v in row] for row in exact]
    actual=recover(out)
    result=inspect(actual,result=True)
    need(out["request"]==q and out["source_sha256"]==sha256(raw_input).hexdigest() and
         out["request_sha256"]==sha256(request).hexdigest() and out["shape"]==[2,3]
         and out["mean_dtype"]=="float64" and out["coverage_dtype"]=="int32"
         and out["units"]=="degree_Celsius" and out["calendar"]=="proleptic_gregorian"
         and out["time_units"]=="seconds since 2020-01-01 00:00:00","source binding and output types")
    need(result["window"]["values"]==[a for a,b in q["windows"]] and
         result["window_bounds"]["values"]==[v for w in q["windows"] for v in w] and
         result["station"]["values"]==q["stations"],"coordinates and exact read order")
    need(result["window"]["attrs"]=={"units":out["time_units"],"calendar":out["calendar"],"bounds":"window_bounds"}
         and result["coverage_seconds"]["attrs"]=={"units":"s"}
         and result["coverage_seconds"]["type"]==4 and result["coverage_seconds"]["shape"]==[2,3]
         and result["coverage_seconds"]["axes"]==["window","station"]
         and result["coverage_seconds"]["values"]==[v for row in cov for v in row]
         and json.dumps(out["coverage_seconds"])==json.dumps(cov),"coverage fields")
    v=result["temperature_mean"]
    need(v["type"]==6 and v["axes"]==["window","station"] and v["shape"]==[2,3] and
         v["filters"]==[1,1,4] and v["attrs"]=={"units":"degree_Celsius","_FillValue":-9999.,
                              "cell_methods":"window: mean","ancillary_variables":"coverage_seconds"},
         "compressed Float64 CF schema")
    expected=[-9999. if a is None else a for r in want for a in r]
    need(struct.pack("<6d",*v["values"])==struct.pack("<6d",*expected) and
         json.dumps(want)==json.dumps(out["mean"]),"typed native decode / exact mean")
    m=json.loads(schema)
    ptr=struct.unpack_from("<Q",actual,m["chunk_pointer"])[0]
    size=struct.unpack_from("<I",actual,m["chunk_key_size"])[0]
    need(ptr==m["bytes"] and ptr+size==len(actual) and
         struct.unpack_from("<Q",actual,m["superblock_eof"])[0]==len(actual),"single appended chunk offset")
    raw=inflate(actual[ptr:ptr+size],48)
    unshuffled=b"".join(raw[j::6] for j in range(6))
    need(unshuffled==struct.pack("<6d",*expected),"exact payload bytes after independent shuffle reversal")
    label=lambda x: None if x is None else str(x)
    return dict(windows=2,stations=3,cells=6,observed_input_samples=len(native["temperature"]["values"]),
                missing_output=sum(v is None for row in want for v in row),
                zero_coverage=sum(v==0 for row in cov for v in row),coverage=cov,
                exact_means=[[label(v) for v in row] for row in exact],compressed_chunk_bytes=size,
                output_sha256=sha256(actual).hexdigest())


if __name__=="__main__":
    files=list(map(Path,sys.argv[1:])) or [D/x for x in ("input.nc","request.json","schema.json")]
    if len(files) not in (3,4): raise ValueError("source .nc, request, schema, optional NEW output")
    o=json.load(sys.stdin)
    result=audit(o,*(p.read_bytes() for p in files[:3]))
    if len(files)==4:
        with files[3].open("xb") as f:f.write(recover(o))
    print(json.dumps(result,sort_keys=True))
