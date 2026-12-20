import json
import math
import sys
from fractions import Fraction

def one(p):
    assert set(p)=={'bbox','lengths','numpy','points','total','types','version'}
    assert p['version']=='1.8.0' and p['numpy']=='2.5.4'
    assert p['types']==['Line','QuadraticBezier']
    assert p['bbox']==[0,12,0,4]
    expected=[[10+2*t,4*t*(1-t)] for t in (Fraction(1,4),Fraction(1,2),Fraction(3,4))]
    assert p['points']==expected
    # Integrate sqrt((dx/dt)^2+(dy/dt)^2) analytically for this parabola.
    arc=math.sqrt(5)+math.asinh(2)/2
    assert type(p['lengths']) is list and len(p['lengths'])==2
    vals=[*p['lengths'],p['total']]
    assert all(type(x) in (int,float) and math.isfinite(x) for x in vals)
    err=max(abs(a-b) for a,b in zip(vals,[5,arc,5+arc]))
    assert err<=1e-10
    return {"checked_curve_points":3,"checked_lengths":3,"checked_bbox_extrema":4,"max_abs_length_error":err}

raw=sys.stdin.buffer.read(4001)
assert raw.endswith(b'\n') and raw.count(b'\n')==1 and len(raw)<4000
print(json.dumps(one(json.loads(raw)),sort_keys=True,allow_nan=False))
