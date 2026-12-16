"""Create native NPZ bytes with only stdlib, no shared NumPy serializer."""
from io import BytesIO
from pathlib import Path
from struct import pack
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

OBS=[(42,1700000040,0,True),(42,1700000050,0,False),
     (9,1700000040,-8,True),(9,1700000060,33,True),
     (77,1700000040,0,False),(77,1700000080,0,False),
     (42,1700000130,12,True),(9,1700000170,0,True),
     (42,1700000140,18,True),(42,1700000180,-30,True)]
ST=[(77,"北"),(9,"μ-9"),(42,"A42"),(11,"🧪")]

def npy(descr,shape,data):
    h=repr({"descr":descr,"fortran_order":False,"shape":shape}).encode('latin1')
    h+=b" "*((-11-len(h))%64)+b"\n"
    return b"\x93NUMPY\x01\0"+pack("<H",len(h))+h+data

def ucs(s,n):
    return s[:n].encode("utf-32-le").ljust(n*4,b"\0")

def make(rows=OBS, stations=ST):
    a=npy([('sensor','<u2'),('ts','>i8'),('raw','>i2'),('valid','|b1')],(len(rows),),
          b''.join(pack('<H',k)+pack('>qhB',t,x,v) for k,t,x,v in rows))
    b=npy([('sensor','<u2'),('label','<U4')],(len(stations),),b''.join(pack('<H',k)+ucs(s,4) for k,s in stations))
    c=npy('<U8',(),ucs('count/4',8))
    dst=BytesIO()
    with ZipFile(dst,'w') as z:
        for name,data in [('observations.npy',a),('stations.npy',b),('units.npy',c)]:
            zi=ZipInfo(name,(2020,1,1,0,0,0))
            z.writestr(zi,data,ZIP_DEFLATED,compresslevel=9)
    return dst.getvalue()

if __name__=='__main__':
    Path('input.npz').write_bytes(make())
