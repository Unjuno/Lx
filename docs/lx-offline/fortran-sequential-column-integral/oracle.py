"""Independent sequential-record parser, physical unit conversion and exact arithmetic."""
from base64 import b64decode
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from struct import unpack
import json,sys

def records(blob):
    pos=0
    while pos<len(blob):
        count=int.from_bytes(blob[pos:pos+4],"little")
        end=pos+4+count
        assert 0<count<=8192 and end+4<=len(blob)
        assert blob[pos:pos+4]==blob[end:end+4]
        yield blob[pos+4:end]
        pos=end+4

def verify(raw,item):
    out=b64decode(item['binary_base64'],validate=True)
    assert item['input_sha256']==sha256(raw).hexdigest() and item['binary_sha256']==sha256(out).hexdigest()
    h,unit,station,dz,q,f=records(raw)
    h2,u2,i2,c2,d2,q2,f2=records(out)
    magic,ver,flg,n,k=unpack('<4sHHII',h)
    assert (magic,ver,flg)==(b'LXFS',1,0) and unpack('<4sHHII',h2)==(b'LXFR',1,0,n,k)
    assert unit==b'concentration=kg/m3-quarter-grid;thickness=mm'
    assert u2==b'integral=1/4000-kg/m2;covered=mm'
    assert station==i2 and len(f2)==n and set(f2)<={0,1}
    ident=unpack(f'<{n}q',station)
    thickness=unpack(f'<{k}i',dz)
    vals=unpack(f'<{n*k}d',q)
    assert len(f)==len(vals) and set(f)<={0,1}
    coverage=[]; integral=[]; count=[]
    for idx in range(n):
        take=[(i,idx*k+i) for i in range(k) if f[idx*k+i]]
        # SI kg/m2 checked independently first. Four thousand units per kg/m2.
        exact=sum((Fraction.from_float(vals[j])*Fraction(thickness[i],1000) for i,j in take),Fraction(0))
        scaled=exact*4000
        assert scaled.denominator==1
        coverage.append(sum(thickness[i] for i,j in take))
        count.append(len(take))
        integral.append(scaled.numerator)
    assert unpack(f'<{n}i',c2)==tuple(count)
    assert unpack(f'<{n}q',d2)==tuple(coverage)
    assert unpack(f'<{n}q',q2)==tuple(integral)
    assert tuple(f2)==tuple(int(k>0) for k in count)
    return dict(bytes=len(out),sha256=sha256(out).hexdigest(),dims=[k,n],metadata=u2.decode('ascii'),
                stations=list(ident),integral_ticks=integral,covered_mm=coverage,valid_layers=count,
                observed=list(f2),records=7)

if __name__=='__main__':
    print(json.dumps(verify(Path("input.bin").read_bytes(),json.load(sys.stdin)),sort_keys=True))
