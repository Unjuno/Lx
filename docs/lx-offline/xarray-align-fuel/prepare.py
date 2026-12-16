"""Reproduce the profiling-only and lower-overhead variants of reviewed job."""
import argparse
from hashlib import sha256
from pathlib import Path

BASE_JOB="36d25d09944baa531cbf222cece90f5d52d802f4eea80cdb265c27d2a316f4d1"; BASE_LOADER="df1834a2125acb0153d42aa8278964d0d523b5437eb092f30e0c4a4c469b22c0"
SEQUENCE=("stdlib","h5netcdf","numpy","xarray","envelopes","left_loaded","right_loaded","alignment_and_types","serialized")


def exact(s, old, new):
    if s.count(old)!=1:
        raise ValueError("unexpected source context: "+old[:80])
    return s.replace(old,new,1)


def check(p,h):
    raw=p.read_bytes()
    if sha256(raw).hexdigest()!=h:
        raise ValueError("unexpected immutable input")
    return raw.decode("utf-8")


def trace_job(job):
    job=exact(job,'os.environ["H5NETCDF_READ_BACKEND"]="pyfive"','''def phase(label):
    os.write(2,("LX_PROFILE:"+label+"\\n").encode("ascii"))


phase("stdlib")
os.environ["H5NETCDF_READ_BACKEND"]="pyfive"''')
    job=exact(job,"import h5netcdf\nimport numpy as np\nimport xarray as xr",
              '''import h5netcdf
phase("h5netcdf")
import numpy as np
phase("numpy")
import xarray as xr
phase("xarray")''')
    job=exact(job,"    r,ru=source(right_raw,dim,col,var)","    phase('left_loaded')\n    r,ru=source(right_raw,dim,col,var)\n    phase('right_loaded')")
    job=exact(job,'        out=analyze(netcdf("left"),netcdf("right"),get("input/request.json",1024))',
              '''        inputs=netcdf("left"),netcdf("right"),get("input/request.json",1024)
        phase("envelopes")
        out=analyze(*inputs)
        phase("alignment_and_types")''')
    return exact(job,"    print(encoded)","    phase('serialized')\n    print(encoded)")


def trace_loader(loader):
    loader=exact(loader,"  const wr=bound.fd_write;","  const fuelTrace=[];\n  const wr=bound.fd_write;")
    loader=exact(loader,"  if(wr)bound.fd_write=(fd,...args)=>fd===1||fd===2?wr(fd,...args):notCapable;",
                 """  if(wr)bound.fd_write=(fd,...args)=>{
   if(fd===2)fuelTrace.push(fuel-wasi.inst.exports.__l1_remaining.value);
   return fd===1||fd===2?wr(fd,...args):notCapable;
  };""")
    return exact(loader,"return {exit_code,stdout:out.text()","return {fuelTrace,exit_code,stdout:out.text()")


def optimized(job):
    job=exact(job,"        return data,unit","        return data,unit")
    a=job.index("    with xr.open_dataset(BytesIO(raw)")
    b=job.index('        require(ds.indexes',a)
    c=job.index("        return data,unit",b)+len("        return data,unit")
    inner='\n'.join("    "+line for line in job[b:c].splitlines())
    replacement='''        # The upstream store accepts the already validated handle. Its close and the
        # outer File close are idempotent; no array escapes until load() completes.
        from xarray.backends.h5netcdf_ import H5NetCDFStore
        store=H5NetCDFStore(native,mode="r",lock=False)
        with xr.open_dataset(store,engine="store",decode_times=False,mask_and_scale=True,
                             chunks=None) as ds:
'''+inner
    job=job[:a]+replacement+job[c:]
    job=exact(job,"    has_l=xr.ones_like(l,dtype=np.int8)\n    has_r=xr.ones_like(r,dtype=np.int8)\n","")
    job=exact(job,"    pl=has_l.reindex({dim:rows,col:cols},fill_value=0).values==1\n    pr=has_r.reindex({dim:rows,col:cols},fill_value=0).values==1",
              """    def present(source):
        # Presence is the Cartesian product of the original axis membership.
        return (np.isin(rows,source[dim].values)[:,None] &
                np.isin(cols,source[col].values)[None,:])
    pl,pr=present(l),present(r)""")
    return job


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for k in ("job","loader","output"):
        parser.add_argument(k,type=Path)
    a=parser.parse_args()
    j=check(a.job,BASE_JOB)
    l=check(a.loader,BASE_LOADER)
    for mode,text in (("trace",trace_job(j)),("optimized",optimized(j))):
        dst=a.output/mode
        dst.mkdir(parents=True,exist_ok=False)
        (dst/"job.py").write_text(text)
        (dst/"site-wasi-runtime.mjs").write_text(trace_loader(l) if mode=="trace" else l)
