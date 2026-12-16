"""Independent raw ZIP+NPY, positional channel/segment and integer reference."""
from ast import literal_eval
from base64 import b64decode
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import itertools,json,struct,sys,zipfile

def npy(b,descr,shape,payload):
    assert b[:8]==b'\x93NUMPY\1\0'
    j=10+int.from_bytes(b[8:10],"little")
    assert 10<j<=1024 and j%64==0 and b[j-1]==10
    header=literal_eval(b[10:j].decode("ascii"))
    assert header==dict(descr=descr,shape=shape,fortran_order=False)
    assert b[j:]==payload

def verify(raw, v):
    model=json.loads(raw)
    seg=model["segments"]; n=len(seg); t=sum(len(x["samples"]) for x in seg)
    packed=[]; present=[]; sums=[]; valid=[]; cursor=0
    for group in seg:
        rows=group["samples"]
        per=[0,0,0]; count=[0,0,0]
        for triplet in rows:
            for i,x in enumerate(triplet):
                p=x is not None
                packed.append(x if p else 0); present.append(p)
                if p:per[i]+=x;count[i]+=1
        cursor+=len(rows)
        sums.append(per); valid.append(count)
    assert cursor==t
    pack=lambda fmt,x:struct.pack("<"+fmt*len(x),*x)
    flat=lambda x:list(itertools.chain.from_iterable(x))
    text=lambda seq:b"".join(k.encode("ascii").ljust(8,b"\0") for k in seq)
    lengths=[len(d["samples"]) for d in seg]
    start=[d["start_us"] for d in seg]
    metadata=dict(values=("<i2",(t,3),pack("h",packed)),valid=("|b1",(t,3),bytes(present)),
                  lengths=("<u2",(n,),pack("H",lengths)),start_us=("<u4",(n,),pack("I",start)),
                  segment=("|S8",(n,),text([d["id"] for d in seg])),channel=("|S8",(3,),text(model["channels"])),
                  unit=("|S2",(),model["unit"].encode("ascii")),interval_us=("<u4",(),pack("I",[model["sample_interval_us"]])),
                  sum=("<i8",(n,3),pack("q",flat(sums))),valid_count=("<u2",(n,3),pack("H",flat(valid))))
    z=b64decode(v["base64"],validate=True)
    assert v["npz_sha256"]==sha256(z).hexdigest() and v["input_sha256"]==sha256(raw).hexdigest()
    with zipfile.ZipFile(BytesIO(z)) as f:
        assert f.namelist()==[k+".npy" for k in metadata] and f.testzip() is None
        for name,params in metadata.items():
            i=f.getinfo(name+".npy")
            assert i.compress_type==zipfile.ZIP_DEFLATED and not i.flag_bits&1
            npy(f.read(i),*params)
    return dict(archive_sha256=v["npz_sha256"],bytes=len(z),lengths=lengths,start_us=start,interval_us=model["sample_interval_us"],
                segment=[d["id"] for d in seg],channels=model["channels"],sums=sums,valid_count=valid,
                exact_data_mask_pairs=t*3,measured_zeros=sum(p and x==0 for x,p in zip(packed,present)),
                missing=sum(not p for p in present))

if __name__=="__main__":print(json.dumps(verify(Path("sensors.json").read_bytes(),json.load(sys.stdin)),sort_keys=True))
