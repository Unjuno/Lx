import json
import math
import sys
from fractions import Fraction

def box(positions):
    xs,ys=zip(*positions)
    return min(xs),min(ys),max(xs),max(ys)

def reference(ax,ay,tx,ty):
    def frame(x,y):return ax*x+tx, ay*y+ty
    rect=box([frame(-y,x) for x in (1,4) for y in (2,6)])
    # An axis-aligned circle under these diagonal linear maps is an ellipse.
    center=frame(2,3)
    rx=abs(ax)*Fraction(3,2)
    ry=abs(ay)*Fraction(3,2)
    circle=(center[0]-rx,center[1]-ry,center[0]+rx,center[1]+ry)
    # Horizontal shear by tan(45 deg) = 1 before the child translation.
    path=box([frame(x+y-3,y+4) for x,y in ((0,0),(0,2),(3,2))])
    return {"R":("Rect",rect),"C":("Circle",circle),"P":("Path",path)}

source=(
    ("translate(10 20) scale(2 3)",(2,3,10,20)),
    ("matrix(-1 0 0 2 1 4)",(-1,2,1,4)),
)
raw=sys.stdin.buffer.read(4001)
assert 0<len(raw)<4000 and raw.endswith(b'\n') and raw.count(b'\n')==1
o=json.loads(raw)
assert set(o)=={"schema","version","cases"} and o["schema"]=="lx.svg-affine-boxes/v1"
assert o["version"]=="1.9.6" and len(o["cases"])==2
error=[]
for c,(label,m) in zip(o["cases"],source):
    assert set(c)=={"transform","objects"} and c["transform"]==label
    expected=reference(*m)
    assert set(c["objects"])==set(expected)
    for key,(kind,want) in expected.items():
        got=c["objects"][key]
        assert set(got)=={"type","bbox"} and got["type"]==kind and len(got["bbox"])==4
        assert all(type(a) in (int,float) and math.isfinite(a) for a in got["bbox"])
        error.extend(abs(a-float(b)) for a,b in zip(got["bbox"],want))
assert len(error)==24 and max(error)<=1e-11
print(json.dumps({"affine_variants":2,"typed_objects":6,"bbox_values":len(error),
 "max_absolute_error":max(error)},sort_keys=True,allow_nan=False))
