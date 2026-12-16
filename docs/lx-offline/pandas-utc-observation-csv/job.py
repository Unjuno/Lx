"""Bounded data-only UTC observation CSV summary using genuine pandas."""
import csv
from hashlib import sha256
from datetime import date
from io import BytesIO,StringIO
import json
import re
from zipfile import ZipFile

import pandas as pd

HEADER=["timestamp","sensor","value_milli","verified"]
STAMP=re.compile(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
SENSOR=re.compile(r"[A-Za-z][A-Za-z0-9-]{0,11}")
INTEGER=re.compile(r"0|-?[1-9][0-9]{0,6}")
MAX_BYTES=8192
TYPES={"bucket":"UTC hour","sensor":"string","observations":"int64","valid":"int64",
       "missing":"int64","min":"nullable int64","max":"nullable int64","total":"nullable int64",
       "mean":"nullable float64","verified_true":"int64","verified_false":"int64",
       "verified_missing":"int64"}


def require(ok,message):
    if not ok:
        raise ValueError(message)


def lexical(raw):
    require(type(raw) is bytes and 1<=len(raw)<=MAX_BYTES and b"\0" not in raw,"CSV byte bounds")
    text=raw.decode("ascii")
    require(all(ord(c)>=32 or c in "\n\r" for c in text),"CSV control character")
    rows=list(csv.reader(StringIO(text,newline=""),strict=True))
    require(2<=len(rows)<=65 and rows[0]==HEADER,"CSV header or row count")
    for row in rows[1:]:
        require(len(row)==4,"CSV field count")
        stamp,sensor,value,verified=row
        require(STAMP.fullmatch(stamp) is not None and SENSOR.fullmatch(sensor) is not None,
                "strict UTC timestamp or sensor shape")
        date.fromisoformat(stamp[:10])
        require(int(stamp[11:13])<24 and int(stamp[14:16])<60 and int(stamp[17:19])<60,"UTC clock range")
        require(value=="" or (INTEGER.fullmatch(value) is not None and abs(int(value))<=1000000),
                "nullable bounded Int64")
        require(verified in ("","true","false"),"nullable Boolean")
    return len(rows)-1


def analyze(raw):
    n=lexical(raw)
    df=pd.read_csv(BytesIO(raw),engine="c",memory_map=False,na_filter=True,keep_default_na=False,
                   na_values={"value_milli":[""],"verified":[""]},
                   dtype={"timestamp":"string","sensor":"string","value_milli":"Int64",
                          "verified":"boolean"},true_values=["true"],false_values=["false"])
    require(df.columns.tolist()==HEADER and len(df)==n,"C parser row/header fidelity")
    require(str(df.value_milli.dtype)=="Int64" and str(df.verified.dtype)=="boolean"
            and df.timestamp.dtype.name=="string" and df.sensor.dtype.name=="string","typed columns")
    stamps=pd.to_datetime(df.timestamp,format="%Y-%m-%dT%H:%M:%SZ",utc=True,errors="raise")
    bins=stamps.dt.floor("h")
    require(not bins.isna().any(),"null timestamp")
    df["bucket"]=bins
    require(len(df[["bucket","sensor"]].drop_duplicates())<=16,"hour/sensor group limit")
    g=df.groupby(["bucket","sensor"],sort=True,observed=True)
    count=g.value_milli.count()
    size=g.size()
    sums=g.value_milli.sum(min_count=1)
    mins=g.value_milli.min()
    maxs=g.value_milli.max()
    means=g.value_milli.mean()
    flags=g.verified.count()
    true=g.verified.sum()
    require(tuple(str(x.dtype) for x in (sums,mins,maxs,means))==
            ("Int64","Int64","Int64","Float64"),"nullable reductions")
    result=[]
    def maybe(x,cast):
        return None if pd.isna(x) else cast(x)
    for key,rows in size.items():
        when,sensor=key
        total=int(rows)
        valid=int(count.loc[key])
        known=int(flags.loc[key])
        confirmed=int(true.loc[key])
        result.append(dict(bucket=when.strftime("%Y-%m-%dT%H:%M:%SZ"),sensor=str(sensor),
                           observations=total,valid=valid,missing=total-valid,
                           min=maybe(mins.loc[key],int),max=maybe(maxs.loc[key],int),
                           total=maybe(sums.loc[key],int),mean=maybe(means.loc[key],float),
                           verified_true=confirmed,verified_false=known-confirmed,
                           verified_missing=total-known))
    require(sum(g["observations"] for g in result)==n,"observation conservation")
    return dict(rows=n,groups=result,types=TYPES,input_types={"sensor":"string",
                "timestamp":"UTC timestamp","value_milli":"Int64","verified":"boolean"},
                value_unit="milli-units",source_sha256=sha256(raw).hexdigest())


def main():
    import pandas._libs.parsers as native
    require(pd.__version__=="3.1.0" and "python315.zip/" in pd.__file__
            and native.TextReader.__module__=="pandas._libs.parsers","genuine pinned pandas C parser")
    with ZipFile("/work/project.zip") as z:
        p=z.getinfo("input/observations.csv")
        require(0<p.file_size<=MAX_BYTES,"pinned CSV envelope bound")
        out=analyze(z.read(p))
    encoded=json.dumps(out,separators=(",",":"),sort_keys=True,allow_nan=False)
    require(len(encoded.encode("utf-8"))<4000,"stdout bound")
    print(encoded)


if __name__=="__main__":
    main()
