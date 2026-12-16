"""Secondary, independent GDAL readback of the output CRS, NoData and cell centers."""
import json
import math
from pathlib import Path
import subprocess
import sys


def read(path,report):
    raw=subprocess.check_output(["gdalinfo","-json",str(path)],timeout=8)
    info=json.loads(raw)
    x,y=report["origin"]
    dx,dy=report["pitch"]
    h,w=report["shape"]
    bands=info["bands"]
    assert info["size"]==[w,h] and info["geoTransform"]==[x,dx,0.,y,0.,-dy]
    assert 'ID["EPSG",4326]' in info["coordinateSystem"]["wkt"]
    assert info["metadata"][""]["AREA_OR_POINT"]=="Area"
    assert info["metadata"]["IMAGE_STRUCTURE"]["COMPRESSION"]=="DEFLATE"
    assert len(bands)==1 and bands[0]["type"]=="Float32" and str(bands[0]["noDataValue"]).lower()=="nan"
    records=subprocess.check_output(["gdal_translate","-q","-of","XYZ",str(path),"/vsistdout/"],timeout=8).decode().splitlines()
    assert len(records)==w*h
    for k,line in enumerate(records):
        lon,lat,val=map(float,line.split())
        i,j=divmod(k,w)
        assert (lon,lat)==(x+(j+.5)*dx,y-(i+.5)*dy)
        expected=report["mean"][i][j]
        assert (math.isnan(val) if expected is None else math.isclose(val,expected,rel_tol=1e-8,abs_tol=1e-12))
    return dict(cells=len(records),dtype=bands[0]["type"],nodata="NaN",crs="EPSG:4326",transform=info["geoTransform"])


if __name__=="__main__":
    print(json.dumps(read(Path(sys.argv[1]),json.load(sys.stdin)),sort_keys=True))
