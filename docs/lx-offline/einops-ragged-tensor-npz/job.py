"""Named-axis real einops batching with explicit observation and padding validity."""
import sys,json,re
from hashlib import sha256
from base64 import b64encode
from io import BytesIO
from zipfile import ZipFile
import numpy as np
import einops

NAME=re.compile(r"[A-Za-z][A-Za-z0-9_]{0,7}")
def need(ok,msg):
    if not ok:raise ValueError(msg)

def unique(items):
    ans={}
    for k,v in items:
        need(k not in ans,"duplicate input key")
        ans[k]=v
    return ans

def read(raw):
    need(0<len(raw)<=4096,"source envelope")
    d=json.loads(raw,object_pairs_hook=unique)
    need(type(d)is dict and set(d)=={"unit","sample_interval_us","channels","segments"} and
         d["unit"]=="um" and type(d["sample_interval_us"])is int and d["sample_interval_us"]==50,"schema")
    c=d["channels"]
    need(type(c)is list and len(c)==3 and all(type(x)is str and NAME.fullmatch(x) for x in c) and len(set(c))==3,
         "channel names")
    parts=d["segments"]
    need(type(parts)is list and 1<=len(parts)<=5,"segment count")
    known=set(); total=0
    for p in parts:
        need(type(p)is dict and set(p)=={"id","start_us","samples"},"segment fields")
        i=p["id"]; t=p["start_us"]; s=p["samples"]
        need(type(i)is str and NAME.fullmatch(i) and i not in known and type(t)is int and 0<=t<=4294967295 and type(s)is list,
             "segment identity, time or dtype")
        total+=len(s);need(total<=64 and t+max(0,len(s)-1)*50<=4294967295,"observation count or timestamp overflow")
        known.add(i)
        for row in s:
            need(type(row)is list and len(row)==3 and all(x is None or type(x)is int and -32768<=x<=32767 for x in row),
                 "typed int16 observation")
    return d

def process(raw):
    source=read(raw)
    need(einops.__version__=="0.8.2" and (sys.platform!="wasi" or
         "python315.zip/einops/__init__.py" in einops.__file__),"unexpected Einops source")
    chunks=[]; masks=[]
    for p in source["segments"]:
        rows=p["samples"]
        v=np.asarray([[0 if x is None else x for x in r] for r in rows],dtype="<i2").reshape((-1,3))
        valid=np.asarray([[x is not None for x in r] for r in rows],dtype="?").reshape((-1,3))
        chunks.append(v);masks.append(valid)
    values,shapes=einops.pack(chunks,"* c")
    valid,mshapes=einops.pack(masks,"* c")
    need(shapes==mshapes and all(arr.shape[0]==shape[0] for arr,shape in zip(chunks,shapes)),"variable lengths")
    data=einops.unpack(values,shapes,"* c")
    observed=einops.unpack(valid,shapes,"* c")
    need(all(np.array_equal(v,r) and np.array_equal(m,q) for v,r,m,q in zip(chunks,data,masks,observed)),
         "upstream pack/unpack loss")
    sums=[]; counts=[]
    for x,mask in zip(data,observed):
        cx=einops.rearrange(x,"t c -> c t").astype("<i8")
        cm=einops.rearrange(mask,"t c -> c t")
        sums.append(einops.reduce(np.where(cm,cx,0),"c t -> c","sum"))
        counts.append(einops.reduce(cm.astype("<i8"),"c t -> c","sum"))
    arrays=dict(
        values=values.astype("<i2"),valid=valid.astype("?"),
        lengths=np.asarray([f[0] for f in shapes],dtype="<u2"),
        start_us=np.asarray([d["start_us"] for d in source["segments"]],dtype="<u4"),
        segment=np.asarray([d["id"].encode("ascii") for d in source["segments"]],dtype="S8"),
        channel=np.asarray([s.encode("ascii") for s in source["channels"]],dtype="S8"),
        unit=np.asarray(b"um",dtype="S2"),interval_us=np.asarray(50,dtype="<u4"),
        sum=np.asarray(sums,dtype="<i8"),valid_count=np.asarray(counts,dtype="<u2"))
    output=BytesIO();np.savez_compressed(output,**arrays)
    blob=output.getvalue()
    with np.load(BytesIO(blob),allow_pickle=False) as z:
        need(z.files==list(arrays) and all(z[name].dtype==arr.dtype and z[name].shape==arr.shape and
                                         z[name].tobytes()==arr.tobytes() for name,arr in arrays.items()),"typed NPZ reread")
    return dict(input_sha256=sha256(raw).hexdigest(),npz_sha256=sha256(blob).hexdigest(),base64=b64encode(blob).decode("ascii"))

def run(path):
    with ZipFile(path) as z,z.open("sensors.json") as f:
        raw=f.read(4097);need(not f.read(1),"input envelope")
    out=json.dumps(process(raw),sort_keys=True,separators=(",",":"))
    need(len(out.encode('ascii'))+1<=4000,"ordinary output envelope")
    print(out)
if __name__=="__main__":run("/work/project.zip")
