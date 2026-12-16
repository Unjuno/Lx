"""Independent little-endian TIFF + OME-XML source generator (no tifffile/NumPy)."""
from pathlib import Path
from struct import pack,pack_into
import sys
import zlib

NS="http://www.openmicroscopy.org/Schemas/OME/2016-06"


def fixture(t=2,c=2,h=5,w=6,dx="0.125",dy="0.250",dt="2.5",channels=None,compression=True):
    names=channels or ["Signal"+str(i+1) for i in range(c)]
    channel="".join(f'<Channel ID="Channel:0:{j}" Name="{n}" SamplesPerPixel="1"/>'
                    for j,n in enumerate(names))
    xml=(f'<?xml version="1.0" encoding="UTF-8"?><OME xmlns="{NS}">'
         '<Image ID="Image:0" Name="Synthetic"><Pixels ID="Pixels:0" DimensionOrder="XYZCT" Type="uint16"'
         f' SizeX="{w}" SizeY="{h}" SizeZ="1" SizeC="{c}" SizeT="{t}"'
         f' PhysicalSizeX="{dx}" PhysicalSizeY="{dy}" PhysicalSizeXUnit="&#181;m" PhysicalSizeYUnit="&#181;m"'
         f' TimeIncrement="{dt}" TimeIncrementUnit="s">{channel}'
         f'<TiffData IFD="0" FirstZ="0" FirstC="0" FirstT="0" PlaneCount="{t*c}"/>'
         '</Pixels></Image></OME>\0').encode("ascii")
    out=bytearray(b"II*\x00\x00\x00\x00\x00")
    def add(data):
        if len(out)%2:
            out.append(0)
        pos=len(out)
        out.extend(data)
        return pos
    xo=add(xml)
    last=4
    for k in range(t*c):
        plane=[[((k*19027+i*101+j*7) % 65536) for j in range(w)] for i in range(h)]
        if h>2 and w>3:
            if k==0: plane[1][2]=0
            if k==t*c-1: plane[2][3]=65535
        strips=[pack("<"+"H"*len(line),*line) for rows in range(0,h,2)
                for line in [[v for a in plane[rows:rows+2] for v in a]]]
        if compression:
            strips=[zlib.compress(s,4) for s in strips]
        offsets=[add(s) for s in strips]
        lengths=[len(s) for s in strips]
        n=len(strips)
        a=add(pack("<"+"I"*n,*offsets)) if n>1 else offsets[0]
        b=add(pack("<"+"I"*n,*lengths)) if n>1 else lengths[0]
        fields=[(256,4,1,w),(257,4,1,h),(258,3,1,16),(259,3,1,8 if compression else 1),
                (262,3,1,1),(273,4,n,a),(277,3,1,1),(278,4,1,2),
                (279,4,n,b),(284,3,1,1),(339,3,1,1)]
        if k==0:
            fields.append((270,2,len(xml),xo))
        block=pack("<H",len(fields))+b"".join(pack("<HHII",*f) for f in sorted(fields))+pack("<I",0)
        at=add(block)
        pack_into("<I",out,last,at)
        last=at+len(block)-4
    return bytes(out)


if __name__=="__main__":
    with Path(sys.argv[1]).open("xb") as f:
        f.write(fixture())
