"""Native unformatted-sequential record sample without SciPy or NumPy."""
from pathlib import Path
from struct import pack
IDS=[4294967297,-4294967301,73,6323938622]
THICK=[120,350,1000,125]
FIELD=[(1.25,0.,3.75,8.),(0.,0.,0.,0.),(0.,0.,0.,0.),(1.,1.,1.,1.)]
VALID=[(True,False,True,True),(True,True,True,False),(False,False,False,False),(True,True,True,True)]
IN_UNITS=b"concentration=kg/m3-quarter-grid;thickness=mm"
OUT_UNITS=b"integral=1/4000-kg/m2;covered=mm"

def framed(payload):
    guard=pack('<I',len(payload))
    return guard+payload+guard

def make(ids=IDS,thick=THICK,field=FIELD,valid=VALID):
    n=len(ids); k=len(thick)
    records=[pack('<4sHHII',b'LXFS',1,0,n,k),IN_UNITS,
             pack('<'+'q'*n,*ids),pack('<'+'i'*k,*thick),
             pack('<'+'d'*(n*k),*(v for station in field for v in station)),
             bytes(v for station in valid for v in station)]
    return b''.join(framed(r) for r in records)

if __name__=='__main__':
    Path('input.bin').write_bytes(make())
