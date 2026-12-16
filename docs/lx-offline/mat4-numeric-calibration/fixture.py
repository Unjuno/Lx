"""Emit deterministic typed MATLAB Level-4 directly with struct; no SciPy/NumPy."""
from pathlib import Path
import struct

TAG=((-4,0,19),(32767,-32768,5))
GAIN=((.5,1.25,2.),)
SIGNAL=((1+2j,-3+0j,.5-1j),(-.5+.25j,0-2j,3+4j))
def record(endian,name,k,rows,z=False):
    shape=(len(rows),len(rows[0]));data=[rows[i][j] for j in range(shape[1]) for i in range(shape[0])]
    fmt={0:'d',1:'f',3:'h'}[k]
    title=name.encode('ascii')+b'\0'
    head=struct.pack(endian+"iiiii",(1000 if endian==">" else 0)+k*10,*shape,int(z),len(title))
    if z:
        p=struct.pack(endian+fmt*len(data),*(x.real for x in data))+struct.pack(endian+fmt*len(data),*(x.imag for x in data))
    else:p=struct.pack(endian+fmt*len(data),*data)
    return head+title+p

def make(order=">",tag=TAG,gain=GAIN,signal=SIGNAL):
    return record(order,"tags",3,tag)+record(order,"gain",1,gain)+record(order,"signal",1,signal,True)
if __name__=="__main__":Path("input.mat").write_bytes(make())
