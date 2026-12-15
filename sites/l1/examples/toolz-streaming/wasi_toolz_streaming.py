"""Pure-Python streaming telemetry rollup, with a fixed numeric oracle."""
import csv
from functools import reduce
from io import StringIO
import json
import re
import sys

import toolz

HEADER = ("device", "watts", "duration_s")
HEADER_TEXT = "device,watts,duration_s\n"
SAMPLE = HEADER_TEXT + """a,10,3
b,0,4
a,20,2
c,5,7
b,7,1
a,5,6
b,12,2
c,2,3
"""
WASI_ZIP_PREFIX = "/work/dependency-"
ROW_CAP, GROUP_CAP, CSV_CAP = 64, 8, 4096
CHUNK = 3
ZERO = (0,0,0,0)


def checked_rows(text):
    """Yield validated (device, power W, duration s); never clip input."""
    if type(text) is not str or not text.isascii() or len(text)>CSV_CAP:
        raise ValueError("at most 4096 bytes of ASCII telemetry are allowed")
    rows = csv.reader(StringIO(text,newline=""),strict=True)
    try:
        if tuple(next(rows,())) != HEADER:
            raise ValueError("expected device,watts,duration_s header")
        for index,row in enumerate(rows,1):
            if index>ROW_CAP or len(row)!=3:
                raise ValueError("wrong row width or row count exceeds 64")
            label,w,s = row
            if not re.fullmatch(r"[a-z][a-z0-9_-]{0,11}",label):
                raise ValueError("invalid device label")
            if not all(re.fullmatch(r"(0|[1-9][0-9]{0,5})",v) for v in (w,s)):
                raise ValueError("watts and duration must be canonical decimal integers")
            watts,sec = int(w),int(s)
            if not 0<=watts<=100000 or not 1<=sec<=3600:
                raise ValueError("power or duration outside the supported range")
            yield label,watts,sec
    except csv.Error as exc:
        raise ValueError("invalid telemetry CSV") from exc


def combine(x,y):
    return x[0]+y[0], x[1]+y[1], x[2]+y[2], max(x[3],y[3])


def record(rollup,item):
    _,w,s = item
    return combine(rollup,(1,s,w*s,w))


def aggregate(rows):
    totals,sizes = {},[]
    for part in toolz.partition_all(CHUNK,rows):
        sizes.append(len(part))
        groups = toolz.reduceby(lambda row:row[0],record,part,ZERO)
        totals = toolz.merge_with(lambda cell:reduce(combine,cell),totals,groups)
        if len(totals)>GROUP_CAP:
            raise ValueError("device count exceeds 8")
    names = sorted(totals)
    merged = reduce(combine,totals.values(),ZERO)
    return {"batch_sizes":sizes,"groups":{k:list(totals[k]) for k in names},
            "order":list(toolz.interpose("|",names)),
            "rows":merged[0],"duration_s":merged[1],"energy_ws":merged[2]}


def summarize(text):
    return toolz.pipe(text,checked_rows,aggregate)


def run_fixture():
    if sys.platform=="wasi" and not toolz.__file__.startswith(WASI_ZIP_PREFIX):
        raise RuntimeError("toolz is not mounted from the optional source ZIP")
    result = summarize(SAMPLE)
    if result!={"batch_sizes":[3,3,2],
                "groups":{"a":[3,11,100,20],"b":[3,7,31,12],"c":[2,10,41,5]},
                "order":["a","|","b","|","c"],"rows":8,"duration_s":28,"energy_ws":172}:
        raise ArithmeticError("streaming result differs from the independently totaled oracle")
    empty = summarize(HEADER_TEXT)
    singleton = summarize(HEADER_TEXT+"a,0,1\n")
    at_cap = summarize(HEADER_TEXT+"a,100000,3600\n"*64)
    if (empty!={"batch_sizes":[],"groups":{},"order":[],"rows":0,"duration_s":0,"energy_ws":0}
            or singleton["order"]!=["a"] or singleton["energy_ws"]!=0
            or at_cap["energy_ws"]!=23040000000 or at_cap["batch_sizes"]!=[3]*21+[1]):
        raise ArithmeticError("empty, singleton, or row/power boundary changed")
    rejected=0
    for bad in (HEADER_TEXT+"a,1,2\n"*65,
                HEADER_TEXT+"".join(f"g{i},0,1\n" for i in range(9)),
                HEADER_TEXT+'a,"1,2\n', HEADER_TEXT+"b,1,0\n"):
        try:
            summarize(bad)
        except ValueError:
            rejected+=1
        else:
            raise ValueError("invalid telemetry accepted")
    return {"sample":result,"empty_rows":empty["rows"],"at_cap_energy_ws":at_cap["energy_ws"],
            "boundary_rejections":rejected}


if __name__=="__main__":
    print(json.dumps(run_fixture(),sort_keys=True,separators=(",",":"),allow_nan=False))
