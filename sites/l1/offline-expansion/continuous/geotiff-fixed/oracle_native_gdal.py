#!/usr/bin/env python3
"""Independent native-GDAL XYZ and descriptor oracle for the retained official GeoTIFF."""
import hashlib
import json
from fractions import Fraction
from pathlib import Path
import re
import struct
import sys

p=Path(sys.argv[1])
info=json.loads((p/"int16.gdalinfo.json").read_bytes())
xyz=[(Fraction(x),Fraction(y),int(z)) for x,y,z in
     (row.split() for row in (p/"int16.xyz").read_text().splitlines())]
raw=(p/"int16.tif").read_bytes()
w,h=info["size"]
assert (w,h)==(20,20) and len(xyz)==w*h
band,=info["bands"]
assert band["type"]=="Int16" and band["checksum"]==4672 and "noDataValue" not in band
wkt=info["coordinateSystem"]["wkt"]
epsg=int(re.findall(r'ID\["EPSG",([0-9]+)\]',wkt)[-1])
assert epsg==26711 and info["metadata"][""]["AREA_OR_POINT"]=="Area"
gt=info["geoTransform"]
assert gt==[440720.0,60.0,0.0,3751320.0,0.0,-60.0]
values=[v for x,y,v in xyz]
assert sum(values)==50706
roi=[441200.,3750600.,441440.,3750840.]
cropped=[(x,y,v) for x,y,v in xyz if roi[0]<=x<roi[2] and roi[1]<=y<roi[3]]
assert len(cropped)==16
rs=sum(v for x,y,v in cropped)
assert rs==1941
coords=lambda r:[float(r[0]),float(r[1])]
print(json.dumps({
    "file":{"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()},
    "dtype":"int16","shape":[h,w],"epsg":epsg,"pixel_is_area":True,"geotransform":gt,
    "pixel_sha256":hashlib.sha256(struct.pack("<400h",*values)).hexdigest(),"sum":sum(values),
    "first_center":coords(xyz[0]),"last_center":coords(xyz[-1]),
    "roi":{"bounds":roi,"samples":[[v for _,_,v in cropped[i:i+4]] for i in (0,4,8,12)],
           "centers":[coords(cropped[0]),coords(cropped[-1])],"sum":rs,"mean":float(Fraction(rs,16))}
},sort_keys=True,separators=(",",":")))

