#!/usr/bin/env python3
"""Bounded real GeoTIFF read and world-coordinate ROI for one pinned fixture."""
import base64
import hashlib
import json
from pathlib import Path
import struct
import sys

PIN="46ae0ee64dfc7818a56fcc3ed65e11c058326448f4b2c681c120ca8cab7fc686"
ROI=(441200.0,3750600.0,441440.0,3750840.0)
DT={2:1,3:2,4:4,12:8}
PROFILE_TAGS={256,257,258,259,262,273,277,278,279,284,339,33550,33922,34735,34737}

def require(ok, why):
    if not ok:
        raise ValueError(why)

def checksum(data):
    return hashlib.sha256(data).hexdigest()

def read_fixed(raw):
    require(type(raw) is bytes and len(raw)==1136 and checksum(raw)==PIN,"unapproved fixture digest/size")
    require(raw[:4]==b"II*\0","classic little-endian TIFF only")
    ifd,=struct.unpack_from("<I",raw,4)
    require(8<=ifd<=len(raw)-6,"IFD bounds")
    n,=struct.unpack_from("<H",raw,ifd)
    end=ifd+2+12*n+4
    require(n==15 and end<=len(raw) and struct.unpack_from("<I",raw,end-4)==(0,),
            "one bounded IFD, no overview")
    members={}
    for i in range(n):
        at=ifd+2+12*i
        tag,typ,count=struct.unpack_from("<HHI",raw,at)
        require(tag not in members and tag in PROFILE_TAGS and typ in DT and 0<count<=24,"unexpected TIFF member")
        width=DT[typ]*count
        if width<=4:
            start=at+8
        else:
            start,=struct.unpack_from("<I",raw,at+8)
            require(end<=start<=len(raw)-width,"external metadata bounds")
        members[tag]=(typ,count,raw[start:start+width])
    require(set(members)==PROFILE_TAGS,"required tags missing")

    def values(tag,typ,count,fmt):
        actual,n,data=members[tag]
        require(actual==typ and n==count,"invalid TIFF field type/count")
        return struct.unpack("<"+fmt,data)

    w,=values(256,3,1,"H")
    h,=values(257,3,1,"H")
    bits,=values(258,3,1,"H")
    compression,=values(259,3,1,"H")
    sample_format,=values(339,3,1,"H")
    require((w,h,bits,compression,sample_format)==(20,20,16,1,2),"not fixed uncompressed I16 grid")
    require([values(t,3,1,"H")[0] for t in (262,277,278,284)]==[1,1,h,1],"unsupported strip/layout")
    start,=values(273,4,1,"I")
    length,=values(279,4,1,"I")
    require(length==2*w*h and 8<=start<=ifd-length,"pixel strip bounds")
    image=raw[start:start+length]
    grid=struct.unpack("<400h",image)

    sx,sy,sz=values(33550,12,3,"3d")
    tie_i,tie_j,tie_k,tie_x,tie_y,tie_z=values(33922,12,6,"6d")
    require(sx>0 and sy>0 and (sz,tie_k,tie_z)==(0.,0.,0.),"scaled 2D north-up only")
    x0,y0=tie_x-tie_i*sx,tie_y+tie_j*sy
    keys=values(34735,3,24,"24H")
    require(keys[:4]==(1,1,0,5),"unexpected GeoKey version/count")
    entries={}
    for k,loc,count,v in zip(*(iter(keys[4:]),)*4,strict=True):
        require(k not in entries,"repeated GeoKey")
        entries[k]=(loc,count,v)
    require(entries=={1024:(0,1,1),1025:(0,1,1),1026:(34737,21,0),3072:(0,1,26711),3076:(0,1,9001)},
            "supported fixture projection/PixelIsArea/metre only")
    typ,count,label=members[34737]
    require(typ==2 and count==22 and label==b"NAD27 / UTM zone 11N|\0","GeoTIFF citation mismatch")
    xmin,ymin,xmax,ymax=ROI

    def xy(i,j):
        return [x0+(i+.5)*sx,y0-(j+.5)*sy]

    rows=[]
    centers=[]
    for j in range(h):
        found=[]
        for i in range(w):
            x,y=xy(i,j)
            if xmin<=x<xmax and ymin<=y<ymax:
                found.append(grid[j*w+i])
                centers.append([x,y])
        if found: rows.append(found)
    require(len(rows)==4 and all(len(row)==4 for row in rows),"unexpected world-coordinate ROI shape")
    total=sum(sum(row) for row in rows)
    return {"file":{"bytes":len(raw),"sha256":PIN},"dtype":"int16","shape":[h,w],"epsg":26711,
            "pixel_is_area":True,"geotransform":[x0,sx,0.,y0,0.,-sy],
            "pixel_sha256":checksum(image),"sum":sum(grid),"first_center":xy(0,0),"last_center":xy(w-1,h-1),
            "roi":{"bounds":ROI,"samples":rows,"centers":[centers[0],centers[-1]],
                   "sum":total,"mean":total/16}}

if __name__=="__main__":
    if sys.platform=="wasi":
        with Path("/work/int16.tif.b64").open("rb") as f:
            encoded=f.read(1517)
        require(len(encoded)==1516,"unexpected bounded carrier")
        data=base64.b64decode(encoded,validate=True)
    else:
        require(len(sys.argv)==2,"usage: python3 geotiff_fixed_case.py INT16_TIFF")
        data=Path(sys.argv[1]).read_bytes()
    print(json.dumps(read_fixed(data),sort_keys=True,separators=(",",":")))

