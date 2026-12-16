"""Duration-weighted CF packed observations and narrow compressed NetCDF4 writeback."""
from base64 import b64decode,b64encode
from hashlib import sha256
from io import BytesIO
import json
import os
import struct
from zipfile import ZipFile
import zlib

os.environ["H5NETCDF_READ_BACKEND"]="pyfive"
import h5netcdf
import numpy as np
import xarray as xr
from xarray.backends.h5netcdf_ import H5NetCDFStore

SCHEMA_SHA="057bb3296189bd90d9203366e37e14e74549f3857d29c453a4831ccc3a1ec780"
UNITS="seconds since 2020-01-01 00:00:00"
CALENDAR="proleptic_gregorian"
UNIT="degree_Celsius"
FILL=-9999.0


def require(ok,why):
    if not ok:
        raise ValueError(why)


def pairs(items):
    d=dict(items)
    require(len(d)==len(items),"duplicate request key")
    return d


def request(raw):
    require(type(raw) is bytes and 0<len(raw)<=512,"bounded request")
    q=json.loads(raw.decode("ascii"),object_pairs_hook=pairs)
    require(type(q) is dict and set(q)=={"stations","windows","minimum_coverage_ppm"},"request keys")
    st,w,ppm=[q[k] for k in ("stations","windows","minimum_coverage_ppm")]
    require(type(st) is list and len(st)==3 and all(type(x) is int and 1<=x<=10000 for x in st)
            and len(set(st))==3,"three distinct station labels")
    require(type(w) is list and len(w)==2 and all(type(x) is list and len(x)==2 and
            all(type(n) is int and 0<=n<=3600 for n in x) and 0<x[1]-x[0]<=600 for x in w)
            and w[0][1]<=w[1][0],"two sorted nonoverlapping half-open windows")
    require(type(ppm) is int and 0<=ppm<=10**6,"coverage threshold ppm")
    return q


def lookup3(data):
    """Hash a nonempty, little-endian HDF5 metadata block (Jenkins lookup3)."""
    word = 0xFFFFFFFF

    def rotate(value, bits):
        return ((value << bits) & word) | (value >> (32-bits))

    if not data:
        raise ValueError("empty metadata")
    a = b = c = (0xDEADBEEF + len(data)) & word
    for start in range(0, len(data), 12):
        block = data[start:start+12].ljust(12, b"\0")
        u, v, w = struct.unpack("<III", block)
        a, b, c = (a+u) & word, (b+v) & word, (c+w) & word
        if start+12 < len(data):
            for bits in (4, 6, 8, 16, 19, 4):
                a, b, c = b, (b+c) & word, ((a-c) & word) ^ rotate(c, bits)
    state = [a, b, c]
    for i, bits in enumerate((14, 11, 25, 16, 4, 14, 24)):
        destination = (i+2) % 3
        previous = state[destination-1]
        state[destination] = ((state[destination] ^ previous) - rotate(previous, bits)) & word
    return state[-1]



def encode(schema,q,coverage,mean):
    require(type(schema) is bytes and sha256(schema).hexdigest()==SCHEMA_SHA,"pinned zeroed output schema")
    m=json.loads(schema)
    b=bytearray(zlib.decompress(b64decode(m["template_b64"],validate=True)))
    require(len(b)==m["bytes"] and sha256(b).hexdigest()==m["template_sha256"],"exact template bytes")
    windows=q["windows"]
    data={"window":[a for a,z in windows],"window_bounds":[v for row in windows for v in row],
          "station":q["stations"],"coverage_seconds":[int(v) for v in coverage.ravel()]}
    for k,(offset,count) in m["slots"].items():
        require(len(data[k])==count and b[offset:offset+4*count]==bytes(4*count),"audited contiguous slot")
        struct.pack_into("<"+"i"*count,b,offset,*data[k])
    flat=[float(f) if np.isfinite(f) else FILL for f in mean.ravel()]
    require(len(flat)==6 and all(v==FILL or -9000<v<9000 for v in flat),"audited output temperatures")
    raw=struct.pack("<6d",*flat)
    chunk=zlib.compress(b"".join(raw[i::8] for i in range(8)),4)
    # The old data allocation is zero-filled; append the new payload and
    # redirect the only chunk pointer without changing other HDF5 structures.
    struct.pack_into("<I",b,m["chunk_key_size"],len(chunk))
    struct.pack_into("<Q",b,m["chunk_pointer"],len(b))
    struct.pack_into("<Q",b,m["superblock_eof"],len(b)+len(chunk))
    checksum=m["superblock_checksum"]
    struct.pack_into("<I",b,checksum,lookup3(bytes(b[:checksum])))
    return bytes(b)+chunk


def open_validated(raw,q):
    require(type(raw) is bytes and 8<len(raw)<=32768 and raw[:8]==b"\x89HDF\r\n\x1a\n",
            "bounded NetCDF4 signature")
    with h5netcdf.File(BytesIO(raw),"r",backend="pyfive") as f:
        require(f.backend=="pyfive" and not f.groups and set(f.dimensions)=={"time","station","bnds"}
                and set(f.variables)=={"time","station","time_bounds","temperature"}
                and not any(d.isunlimited() for d in f.dimensions.values()),"CF fixed schema")
        t,st,bd,v=(f.variables[k] for k in ("time","station","time_bounds","temperature"))
        require(1<=t.shape[0]<=12 and 3<=st.shape[0]<=6 and bd.shape==(t.shape[0],2)
                and t.dimensions==("time",) and st.dimensions==("station",)
                and bd.dimensions==("time","bnds") and v.dimensions==("time","station"),
                "variable dimensions and bounds")
        require(all(a.dtype.kind=="i" and a.dtype.itemsize==4 for a in (t,st,bd))
                and v.dtype.kind=="i" and v.dtype.itemsize==2,"exact packed data types")
        require(dict(t.attrs)=={"units":UNITS,"calendar":CALENDAR,"bounds":"time_bounds"}
                and not st.attrs and not bd.attrs,"time and coordinate metadata")
        require(dict(v.attrs)=={"units":UNIT,"_FillValue":-32768,"scale_factor":0.25,"add_offset":-40.0}
                and v.compression=="gzip" and v.shuffle and v.compression_opts==4
                and v.chunks==v.shape,"compressed CF packing")
        store=H5NetCDFStore(f,mode="r",lock=False)
        with xr.open_dataset(store,engine="store",decode_times=False,decode_timedelta=False,
                             mask_and_scale=True,chunks=None) as d:
            require(d.indexes["time"].is_unique and d.indexes["station"].is_unique,
                    "duplicate coordinate labels")
            sorted_data=d.sortby("time")
            bounds=sorted_data.time_bounds.load().values
            stamps=sorted_data.time.values
            require(np.all((0<=bounds)&(bounds<=3600))
                 and np.all((bounds[:,0]<=stamps)&(stamps<bounds[:,1]))
                 and np.all(bounds[:-1,1]<=bounds[1:,0]),"nonoverlapping ordered sample intervals")
            chosen=sorted_data.temperature.sel(station=q["stations"]).load()
            require(chosen.dtype==np.dtype("float64") and chosen.attrs["units"]==UNIT and
                    chosen.station.values.tolist()==q["stations"],"CF packed decode and station order")
            return chosen,bounds


def run(raw,req,schema):
    q=request(req)
    temp,bounds=open_validated(raw,q)
    w=np.array(q["windows"],dtype=np.int64)
    overlap=np.maximum(0,np.minimum(bounds[:,1,None],w[None,:,1])-np.maximum(bounds[:,0,None],w[None,:,0]))
    durations=(w[:,1]-w[:,0]).astype(np.int64)
    weight=xr.DataArray(overlap,dims=("time","window"),coords={"time":temp.time,"window":w[:,0]})
    seconds=(weight*temp.notnull()).sum("time").transpose("window","station").astype(np.int64)
    total=(weight*temp.fillna(0)).sum("time").transpose("window","station")
    coverage=seconds.values
    keep=(coverage>0)&(coverage*1000000>=durations[:,None]*q["minimum_coverage_ppm"])
    mean=(total/seconds.where(seconds>0)).where(keep).astype(np.float64).values
    encoded=encode(schema,q,coverage,mean)
    with h5netcdf.File(BytesIO(encoded),"r",backend="pyfive") as f:
        require(f.backend=="pyfive" and f.variables["temperature_mean"].compression=="gzip" and
                f.variables["temperature_mean"].shuffle,"wrote compressed result")
        # Re-open the emitted physical bytes through genuine CF decode.
        store=H5NetCDFStore(f,mode="r",lock=False)
        with xr.open_dataset(store,engine="store",decode_times=False,decode_timedelta=False,
                             mask_and_scale=True,chunks=None) as r:
            require(r.station.values.tolist()==q["stations"] and r.window.values.tolist()==w[:,0].tolist()
                    and r.window_bounds.values.tolist()==q["windows"]
                    and np.array_equal(r.coverage_seconds.values,coverage)
                    and np.array_equal(r.temperature_mean.values,mean,equal_nan=True),"fresh typed NetCDF4 readback")
    return dict(schema="LX-CF-duration-v1",codec="zlib+base64",request=q,units=UNIT,
                calendar=CALENDAR,time_units=UNITS,shape=[2,3],mean_dtype="float64",coverage_dtype="int32",
                source_sha256=sha256(raw).hexdigest(),request_sha256=sha256(req).hexdigest(),
                file_sha256=sha256(encoded).hexdigest(),bytes=len(encoded),
                file=b64encode(zlib.compress(encoded,9)).decode("ascii"),
                coverage_seconds=coverage.tolist(),
                mean=[[float(v) if np.isfinite(v) else None for v in row] for row in mean])


def main():
    require(xr.__version__=="2026.9.0" and h5netcdf.__version__=="1.8.3" and
            "python315.zip/" in xr.__file__ and "python315.zip/" in h5netcdf.__file__,"genuine pinned readers")
    with ZipFile("/work/project.zip") as z:
        def get(n,cap):
            i=z.getinfo(n)
            require(0<i.file_size<=cap,"bounded project member")
            return z.read(i)
        raw=b64decode(get("input/source.txt",44000),validate=True)
        r=run(raw,get("input/request.json",512),get("input/schema.json",4096))
    out=json.dumps(r,sort_keys=True,separators=(",",":"),allow_nan=False)
    require(len(out.encode())<4000,"ordinary result cap")
    print(out)


if __name__=="__main__":
    main()
