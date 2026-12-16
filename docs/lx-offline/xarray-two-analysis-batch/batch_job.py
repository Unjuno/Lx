"""One bounded ordinary LX project, two unchanged genuine xarray analyses."""
from base64 import b64decode,b64encode
import json
from zipfile import ZipFile

import alignment
import weighted

MAX_STDIN_BYTES=180224


def require(ok,error):
    if not ok:
        raise ValueError(error)


def decode(z,name,cap):
    i=z.getinfo(name)
    require(0<i.file_size<=cap,"individual NetCDF envelope bound")
    p=json.loads(z.read(i),object_pairs_hook=alignment.pairs)
    require(type(p) is dict and set(p)=={"netcdf_base64"} and
            type(p["netcdf_base64"]) is str,"strict NetCDF envelope")
    s=p["netcdf_base64"]
    blob=b64decode(s,validate=True)
    require(b64encode(blob).decode("ascii")==s,"canonical Base64")
    return blob


def request(z,name,cap):
    i=z.getinfo(name)
    require(0<i.file_size<=cap,"request bound")
    return z.read(i)


def analyze(z):
    names={"batch_job.py","alignment.py","weighted.py","input/alignment/left.json",
           "input/alignment/right.json","input/alignment/request.json",
           "input/weighted/data.json","input/weighted/request.json"}
    require(len(z.namelist())==len(names) and set(z.namelist())==names,"exact batch project shape")
    l=decode(z,"input/alignment/left.json",65562)
    r=decode(z,"input/alignment/right.json",65562)
    a_req=request(z,"input/alignment/request.json",1024)
    w=decode(z,"input/weighted/data.json",87500)
    w_req=request(z,"input/weighted/request.json",2048)
    require(len(l)+len(r)+len(w)+len(a_req)+len(w_req)<=MAX_STDIN_BYTES,"combined raw byte cap")
    # Fully compute both results before writing stdout: no partial success record.
    return dict(schema=1,alignment=alignment.analyze(l,r,a_req),weighted=weighted.analyze(w,w_req))


def main():
    require(alignment.xr is weighted.xr and alignment.h5netcdf is weighted.h5netcdf and
            alignment.np is weighted.np,"shared genuine runtime")
    require(alignment.xr.__version__=="2026.9.0" and alignment.h5netcdf.__version__=="1.8.3" and
            alignment.np.__version__=="2.5.4","fixed scientific profile")
    require(all("python315.zip/" in m.__file__
                for m in (alignment.xr,alignment.h5netcdf,alignment.np)),"genuine package origins")
    with ZipFile("/work/project.zip") as z:
        out=analyze(z)
    encoded=json.dumps(out,sort_keys=True,separators=(",",":"),allow_nan=False)
    require(len(encoded.encode("utf-8"))<4000,"serialized output cap")
    print(encoded)


if __name__=="__main__":
    main()
