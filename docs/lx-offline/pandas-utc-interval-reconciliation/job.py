"""Reconcile exact samples first, then summarize a complete requested UTC interval grid."""
from datetime import datetime,timezone
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile
import pandas as pd
import support

HEAD=b"timestamp,sensor,value_milli,verified"
COUNT=["left_rows","right_rows","exact_pairs","observed_keys","left_valid","right_valid","resolved_count",
       "value_missing","value_conflicts","verified_true","verified_false","verified_missing","verified_conflicts"]
COLS=["start","sensor","coverage",*COUNT,"total","mean"]
TYPES=["UTC interval start","string","string",*["int64"]*len(COUNT),"nullable int64","nullable float64"]


def need(x,m):
    if not x:
        raise ValueError(m)


def object_pairs(items):
    d=dict(items)
    need(len(d)==len(items),"duplicate request key")
    return d


def request(raw):
    need(type(raw) is bytes and 0<len(raw)<=1024,"request byte bound")
    q=json.loads(raw.decode("ascii"),object_pairs_hook=object_pairs)
    need(type(q) is dict and set(q)=={"start","stop","seconds","sensors"},"request schema")
    def time(k):
        text=q[k]
        need(type(text) is str and support.STAMP.fullmatch(text) is not None,"strict UTC boundary")
        return datetime.strptime(text,"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    start,stop=time("start"),time("stop")
    width=q["seconds"]
    need(type(width) is int and width in (60,300,900,3600),"interval width")
    lo,hi=int(start.timestamp()),int(stop.timestamp())
    need(hi>lo and lo%width==hi%width==0,"epoch-aligned nonempty UTC range")
    labels=q["sensors"]
    need(type(labels) is list and 1<=len(labels)<=4 and
         all(type(n) is str and support.SENSOR.fullmatch(n) for n in labels) and
         len(labels)==len(set(labels)),"unique sensor grid")
    n=(hi-lo)//width
    need(n*len(labels)<=16,"grid row cap")
    return (q,start,stop,n)


def read(raw):
    if raw in (HEAD,HEAD+b"\n",HEAD+b"\r\n"):
        # Genuine pandas parses an explicitly empty sensor table with the same schema.
        a=pd.read_csv(BytesIO(raw),engine="c",memory_map=False,
                      dtype={"timestamp":"string","sensor":"string","value_milli":"Int64","verified":"boolean"})
        a["timestamp"]=pd.to_datetime(a["timestamp"],format="%Y-%m-%dT%H:%M:%SZ",utc=True,errors="raise")
        return a
    return support.read(raw)


def analyze(left,right,raw_request):
    q,start,stop,steps=request(raw_request)
    width=q["seconds"]
    sensors=sorted(q["sensors"])
    a,b=read(left),read(right)
    for table in (a,b):
        need(table["sensor"].isin(sensors).all(),"sensor outside requested grid")
        need(((table["timestamp"]>=start)&(table["timestamp"]<stop)).all(),"timestamp outside interval grid")
    j=a.merge(b,on=["timestamp","sensor"],how="outer",sort=True,indicator=True,
              validate="one_to_one",suffixes=("_left","_right"))
    need(tuple(str(j[k].dtype) for k in ("value_milli_left","value_milli_right","verified_left","verified_right"))==
         ("Int64","Int64","boolean","boolean"),"reconciled nullable dtypes")
    value=[support.cell(l,r,int) for l,r in zip(j["value_milli_left"],j["value_milli_right"])]
    quality=[support.cell(l,r,bool) for l,r in zip(j["verified_left"],j["verified_right"])]
    span=f"{width}s"
    j["start"]=j["timestamp"].dt.floor(span)
    j["left_rows"]=j["_merge"].ne("right_only").astype("int64")
    j["right_rows"]=j["_merge"].ne("left_only").astype("int64")
    j["exact_pairs"]=j["_merge"].eq("both").astype("int64")
    j["observed_keys"]=1
    j["left_valid"]=j["value_milli_left"].notna().astype("int64")
    j["right_valid"]=j["value_milli_right"].notna().astype("int64")
    j["value_milli"]=pd.array([v[2] for v in value],dtype="Int64")
    j["resolved_count"]=j["value_milli"].notna().astype("int64")
    j["value_missing"]=pd.array([v[3]=="missing" for v in value],dtype="int64")
    j["value_conflicts"]=pd.array([v[3]=="conflict" for v in value],dtype="int64")
    j["verified_true"]=pd.array([v[2] is True for v in quality],dtype="int64")
    j["verified_false"]=pd.array([v[2] is False for v in quality],dtype="int64")
    j["verified_missing"]=pd.array([v[3]=="missing" for v in quality],dtype="int64")
    j["verified_conflicts"]=pd.array([v[3]=="conflict" for v in quality],dtype="int64")
    g=j.groupby(["start","sensor"],sort=True,observed=True)
    grid=pd.MultiIndex.from_product([pd.date_range(start=start,periods=steps,freq=span),sensors],
                                    names=["start","sensor"])
    counts=g[COUNT].sum().reindex(grid,fill_value=0)
    totals=g["value_milli"].sum(min_count=1).reindex(grid)
    means=g["value_milli"].mean().reindex(grid)
    need(str(totals.dtype)=="Int64" and str(means.dtype)=="Float64","nullable reduction types")
    out=[]
    for i,((edge,sensor),line) in enumerate(counts.iterrows()):
        n=[int(line[k]) for k in COUNT]
        l,r,pairs,un=n[:4]
        cover="both" if l and r else "left_only" if l else "right_only" if r else "none"
        need(l+r-pairs==un and n[6]+n[7]+n[8]==un and sum(n[9:13])==un,"row partition")
        sum_value,mean=totals.iloc[i],means.iloc[i]
        out.append([edge.strftime("%Y-%m-%dT%H:%M:%SZ"),str(sensor),cover,*n,
                    None if pd.isna(sum_value) else int(sum_value),
                    None if pd.isna(mean) else float(mean)])
    need(len(out)==steps*len(sensors) and sum(r[3] for r in out)==len(a)
         and sum(r[4] for r in out)==len(b),"complete grid/source conservation")
    return dict(schema=1,columns=COLS,types=TYPES,value_unit="milli-units",request=q,rows=out,
                sha256=[sha256(k).hexdigest() for k in (left,right,raw_request)])


def main():
    import pandas._libs.parsers as parser
    need(pd.__version__=="3.1.0" and "python315.zip/" in pd.__file__ and
         parser.TextReader.__module__=="pandas._libs.parsers","genuine pandas parser")
    with ZipFile("/work/project.zip") as z:
        def get(name,cap):
            i=z.getinfo(name)
            need(0<i.file_size<=cap,"bounded project input")
            return z.read(i)
        out=analyze(get("input/left.csv",8192),get("input/right.csv",8192),
                    get("input/request.json",1024))
    encoded=json.dumps(out,sort_keys=True,separators=(",",":"),allow_nan=False)
    need(len(encoded.encode("utf-8"))<4000,"stdout bound")
    print(encoded)


if __name__=="__main__":
    main()
