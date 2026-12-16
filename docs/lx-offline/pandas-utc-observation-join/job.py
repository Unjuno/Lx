"""Bounded data-only UTC observation CSV outer one-to-one reconciliation using genuine pandas."""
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


def read(raw):
    n=lexical(raw)
    df=pd.read_csv(BytesIO(raw),engine="c",memory_map=False,na_filter=True,keep_default_na=False,
                   na_values={"value_milli":[""],"verified":[""]},
                   dtype={"timestamp":"string","sensor":"string","value_milli":"Int64",
                          "verified":"boolean"},true_values=["true"],false_values=["false"])
    require(df.columns.tolist()==HEADER and len(df)==n,"C parser row/header fidelity")
    require(str(df.value_milli.dtype)=="Int64" and str(df.verified.dtype)=="boolean"
            and df.timestamp.dtype.name=="string" and df.sensor.dtype.name=="string","typed columns")
    stamps=pd.to_datetime(df.timestamp,format="%Y-%m-%dT%H:%M:%SZ",utc=True,errors="raise")
    require(not stamps.isna().any(),"null timestamp")
    df["timestamp"]=stamps
    require(not df.duplicated(["timestamp","sensor"]).any(),"duplicate timestamp/sensor key")
    return df


COLUMNS=["timestamp","sensor","presence","left_value","right_value","combined_value","value_status",
         "left_verified","right_verified","combined_verified","verified_status"]
TYPES=["UTC second","string","string","nullable int64","nullable int64","nullable int64","string",
       "nullable boolean","nullable boolean","nullable boolean","string"]
CLASSES=("equal","left_only","right_only","conflict","missing")


def cell(left,right,cast):
    l=None if pd.isna(left) else cast(left)
    r=None if pd.isna(right) else cast(right)
    if l is None and r is None:
        return [None,None,None,"missing"]
    if l is None:
        return [None,r,r,"right_only"]
    if r is None:
        return [l,None,l,"left_only"]
    return [l,r,l,"equal"] if l==r else [l,r,None,"conflict"]


def analyze(left,right):
    a,b=read(left),read(right)
    j=a.merge(b,on=["timestamp","sensor"],how="outer",sort=True,validate="one_to_one",
              indicator=True,suffixes=("_left","_right"))
    require(1<=len(j)<=16,"joined key limit")
    require(all(str(j[k].dtype)==dt for k,dt in (("value_milli_left","Int64"),("value_milli_right","Int64"),
                ("verified_left","boolean"),("verified_right","boolean"))),"nullable joined dtypes")
    require(j.sensor.dtype.name=="string" and str(j.timestamp.dt.tz)=="UTC","join key dtypes")
    result=[]
    counts={"presence":dict.fromkeys(("left_only","right_only","both"),0),
            "value":dict.fromkeys(CLASSES,0),"verified":dict.fromkeys(CLASSES,0)}
    keys=[]
    selected=j[["timestamp","sensor","_merge","value_milli_left","value_milli_right","verified_left","verified_right"]]
    for stamp,sensor,source,lv,rv,lf,rf in selected.itertuples(index=False,name=None):
        key=[stamp.strftime("%Y-%m-%dT%H:%M:%SZ"),str(sensor)]
        value=cell(lv,rv,int)
        flag=cell(lf,rf,bool)
        counts["presence"][str(source)]+=1
        counts["value"][value[-1]]+=1
        counts["verified"][flag[-1]]+=1
        keys.append(key)
        result.append(key+[str(source)]+value+flag)
    require(keys==sorted(keys) and all(sum(s.values())==len(j) for s in counts.values()),"union partition/order")
    p=counts["presence"]
    require(p["left_only"]+p["both"]==len(a) and p["right_only"]+p["both"]==len(b),"row conservation")
    return dict(schema=1,inputs={"left_rows":len(a),"right_rows":len(b),
                "left_sha256":sha256(left).hexdigest(),"right_sha256":sha256(right).hexdigest()},
                columns=COLUMNS,types=TYPES,value_unit="milli-units",rows=result,counts=counts)


def main():
    import pandas._libs.parsers as native
    require(pd.__version__=="3.1.0" and "python315.zip/" in pd.__file__
            and native.TextReader.__module__=="pandas._libs.parsers","genuine pinned pandas C parser")
    with ZipFile("/work/project.zip") as z:
        def read_input(side):
            info=z.getinfo("input/"+side+".csv")
            require(0<info.file_size<=MAX_BYTES,"CSV size")
            return z.read(info)
        result=analyze(read_input("left"),read_input("right"))
    encoded=json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False)
    require(len(encoded.encode("utf-8"))<4000,"stdout bound")
    print(encoded)


if __name__=="__main__":
    main()
