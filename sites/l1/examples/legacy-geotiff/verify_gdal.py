"""Independently open the actual LX-emitted file with host GDAL (not Rasterio)."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

p=Path(sys.argv[1]).resolve(strict=True)
expected=json.loads(Path(sys.argv[2]).read_bytes())
data=p.read_bytes()
assert len(data)==expected["artifact_bytes"]
assert hashlib.sha256(data).hexdigest()==expected["actual"]["artifact_sha256"]
env={**os.environ,"GDAL_PAM_ENABLED":"NO","PROJ_NETWORK":"OFF"}

def run(*argv):
    result=subprocess.run(argv, env=env, capture_output=True, text=True,
                          check=True,timeout=10)
    assert not result.stderr,result.stderr
    return result.stdout

info=json.loads(run("gdalinfo","-json",str(p)))
assert info["driverShortName"]=="GTiff"
assert info["size"]==[4,4]
assert len(info["bands"])==1 and info["bands"][0]["type"]=="Int16"
assert info["geoTransform"]==[10,.5,0,20,0,-.5]
srs=run("gdalsrsinfo","-o","epsg",str(p))
assert re.findall(r"EPSG:(\d+)",srs)==["4326"],srs
xyz=[list(map(float,line.split())) for line in
     run("gdal_translate","-q","-of","XYZ",str(p),"/vsistdout/").splitlines()]
assert xyz==[[10.25+.5*col,19.75-.5*row,float(4*row+col)]
            for row in range(4) for col in range(4)]
print(json.dumps({"verification":"independent host GDAL read of actual archived WASI-emitted bytes",
    "gdal":run("gdalinfo","--version").strip(),"driver":"GTiff","dtype":"Int16",
    "epsg":4326,"shape":[4,4],"first_pixel_center":xyz[0][:2],
    "pixels":[int(row[2]) for row in xyz],"sum":sum(int(row[2]) for row in xyz),
    "artifact_bytes":len(data),"artifact_sha256":hashlib.sha256(data).hexdigest(),
    "rasterio_ran":False},indent=2))
