"""Scoped gzip-free true compressed IDL Save records to typed NumPy archive."""
import json,struct,zlib
from io import BytesIO
from hashlib import sha256
from base64 import b64decode,b64encode
from zipfile import ZipFile
import numpy as np
from stream_idl import readsav

SIG=b"SR\x00\x06"
T=(
 (10,1072,"04ddd49454460a01edc8356a477681e5e3c19eb11e868cc4cbd264daafe1d477"),
 (14,36,"d6cd410dd136fed0e2e9e1d597a1ac51b1707efa658334519c7038bd33a32e7b"),
 (19,856,"81f3a08c2203d4c62527ed4dc1563280c3c46d213d59cf006d311eb1b9e11860"),
 (2,28,"ed72c4734a2245e644f334675533967cf85d1343283f32a1092598d3eb737e04"),
 (2,24,"d79541d21518b51abd707097aadae634a4701ee0df559e1d9a9678eeda36412e"),
 (2,36,"229da3a1967bcf84cfbd109bcd69de9b81a2035ca024cd809cb385c2133ecb6a"),
 (2,5848,"9b2f4e3f7784421089c53f002a4d639053823fd0775d1601ec6764ccd86e82b3"),
 (2,532,"b840c153fe2b2b6a7dd1db459b3a88cfc950af15814e79daf76c62eed9ce6897"))
def need(x,msg):
    if not x:raise ValueError(msg)

def guard(raw):
    need(raw.startswith(SIG) and 32<=len(raw)<=4096,"compressed IDL signature/size")
    cursor=4
    for kind,limit,digest in T:
        need(cursor+16<len(raw),"truncated compressed header")
        k,next_at,hi,aux=struct.unpack_from(">IIII",raw,cursor)
        need((k,hi,aux)==(kind,0,0) and cursor+16<next_at<=len(raw)-16,"record order/pointers")
        safe=zlib.decompressobj()
        data=safe.decompress(raw[cursor+16:next_at],limit+1)
        need(len(data)==limit and safe.eof and not safe.unused_data and not safe.unconsumed_tail,"inflated record bound")
        need(sha256(data[:88] if limit==5848 else data).hexdigest()==digest,"record schema/source mismatch")
        cursor=next_at
    need(raw[cursor:]==struct.pack(">IIII",6,0,0,0),"exact end record")

def process(raw):
    guard(raw)
    got=readsav(BytesIO(raw),python_dict=True,uncompressed_file_name=BytesIO())
    need(set(got)=={"i8u","f32","c64","array5d","arrays"},"stock reader field names")
    v=got["array5d"]
    need(v.dtype==np.dtype(">f4") and v.shape==(4,3,4,6,5),"IDL rank/shape/order")
    need(np.isfinite(v).all() and np.all(np.abs(v)<=1024) and np.all(v*4==np.rint(v*4))
         and np.count_nonzero(v)<=64,"audited calibrated grid")
    a=v.reshape(-1,5)
    sums=(a*4).astype(np.int64).sum(axis=0,dtype=np.int64).astype("<i8")
    count=np.count_nonzero(a,axis=0).astype("<u2")
    out=BytesIO()
    arrays=dict(i8u=np.asarray(got["i8u"],dtype="u1"),f32=np.asarray(got["f32"],dtype=">f4"),
                c64=np.asarray(got["c64"],dtype=">c16"),array5d=v,last_axis_sum_quarters=sums,last_axis_nonzero=count)
    np.savez_compressed(out,**arrays)
    z=out.getvalue()
    with np.load(BytesIO(z),allow_pickle=False) as r:
        need(list(r.files)==list(arrays) and all(r[k].shape==a.shape and r[k].dtype==a.dtype and
                                               r[k].tobytes()==a.tobytes() for k,a in arrays.items()),"genuine binary NPZ readback")
    return dict(input_sha256=sha256(raw).hexdigest(),npz_sha256=sha256(z).hexdigest(),base64=b64encode(z).decode("ascii"))

def run(path):
    with ZipFile(path) as z,z.open("source.txt") as f:
        raw=b64decode(f.read(5464),validate=True);need(not f.read(1),"encoded source envelope")
    result=json.dumps(process(raw),sort_keys=True,separators=(",",":"))
    need(len(result.encode("ascii"))+1<=4000,"whole output envelope")
    print(result)
if __name__=="__main__":run("/work/project.zip")
