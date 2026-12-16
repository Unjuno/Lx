"""Genuine NumPy round trip for a tightly bounded, data-only NPZ schema."""
from base64 import b64decode,b64encode
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile,ZIP_STORED,ZIP_DEFLATED
import numpy as np

OBS=np.dtype([("sensor","<u2"),("ts",">i8"),("raw",">i2"),("valid","?")])
ST=np.dtype([("sensor","<u2"),("label","<U4")])
RESULT=np.dtype([("sensor","<u2"),("seen","<u2"),("valid","<u2"),
                 ("sum_counts","<i8"),("min_ts",">i8"),("max_ts",">i8"),
                 ("value_present","?"),("row_present","?")])
NAMES={"observations.npy","stations.npy","units.npy"}
def require(test,text):
    if not test: raise ValueError(text)

def transform(raw):
    require(0<len(raw)<=6144,"compressed input limit")
    with ZipFile(BytesIO(raw)) as z:
        files=z.infolist()
        require(len(files)==3 and {f.filename for f in files}==NAMES,"exact three input arrays")
        require(all(f.compress_type in {ZIP_STORED,ZIP_DEFLATED} and not f.flag_bits&1 and 12<=f.file_size<=8192
                    for f in files),"safe expanded input limits")
        for f in files:
            # Validate NPY preamble/length against fixed file sizes before allocating NumPy arrays.
            with z.open(f) as item:
                version=np.lib.format.read_magic(item)
                require(version==(1,0),"canonical NPY1")
                shape, order, dtype=np.lib.format.read_array_header_1_0(item,max_header_size=1024)
                wanted=(OBS,1,256) if f.filename=="observations.npy" else (ST,1,24) if f.filename=="stations.npy" else (np.dtype("<U8"),0,1)
                require(dtype==wanted[0] and not order and len(shape)==wanted[1] and
                        (not shape or 0<=shape[0]<=wanted[2]),"typed input schema")
                require(item.tell()+dtype.itemsize*(shape[0] if shape else 1)==f.file_size,"typed payload size")
    with np.load(BytesIO(raw),allow_pickle=False,max_header_size=1024) as z:
        obs=z['observations']; stations=z['stations']; units=z['units']
    require(len(stations)>0 and units.item()=="count/4" and all(str(s) for s in stations['label']),"station metadata")
    require(len(set(stations["sensor"].tolist()))==len(stations) and
            len(set(zip(obs["sensor"].tolist(),obs["ts"].tolist())))==len(obs),"duplicate key")
    require(np.isin(obs["sensor"],stations["sensor"]).all() and
            np.all((obs["ts"]>=0)&(obs["ts"]<=4102444800)) and np.all(obs["valid"]|(obs["raw"]==0)),"labels, timestamp or missing payload")
    output=np.zeros(len(stations),dtype=RESULT)
    output['sensor']=stations['sensor']
    for row in output:
        samples=obs[obs['sensor']==row['sensor']]
        present=samples[samples['valid']]
        row['seen'], row['valid']=len(samples),len(present)
        if len(samples):
            row['row_present']=True
            row['min_ts']=samples['ts'].min()
            row['max_ts']=samples['ts'].max()
        if len(present):
            row['value_present']=True
            row['sum_counts']=present['raw'].sum(dtype=np.int64)
    output_file=BytesIO()
    np.savez_compressed(output_file,statistics=output,stations=stations,units=units)
    out=output_file.getvalue()
    with np.load(BytesIO(out),allow_pickle=False,max_header_size=1024) as z:
        require(z['statistics'].dtype==RESULT and np.array_equal(z["statistics"],output) and
                z['stations'].dtype==ST and np.array_equal(z['stations'],stations) and z['units'].item()==units.item(),"upstream recovery")
    return dict(source_sha256=sha256(raw).hexdigest(),archive_sha256=sha256(out).hexdigest(),
                archive_base64=b64encode(out).decode("ascii"))

def run(path):
    with ZipFile(path) as z, z.open("source.txt") as f:
        raw=b64decode(f.read(8192),validate=True)
        require(not f.read(1),"project input limit")
    print(json.dumps(transform(raw),sort_keys=True,separators=(",",":")))

if __name__=="__main__":
    run("/work/project.zip")
