"""Independent MATLAB numeric v4 header, column-major and rational calibration."""
from base64 import b64decode
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json,struct,sys

def matrices(blob,order):
    p=0;r={}
    base=0 if order=="<" else 1000
    while p<len(blob):
        opt,rows,cols,imag,namelen=struct.unpack_from(order+'iiiii',blob,p)
        p+=20; label=blob[p:p+namelen]
        assert label.endswith(b'\0') and b'\0' not in label[:-1]
        name=label[:-1].decode('ascii'); assert name not in r and rows>0 and cols>0 and imag in (0,1)
        p+=namelen
        kind=(opt-base)//10
        assert opt==base+kind*10 and kind in (0,1,3)
        code={0:'d',1:'f',3:'h'}[kind];n=rows*cols
        fmt=order+(code*n)
        w=struct.calcsize(fmt)
        values=struct.unpack_from(fmt,blob,p);p+=w
        z=None
        if imag:z=struct.unpack_from(fmt,blob,p);p+=w
        r[name]=(kind,rows,cols,values,z)
    assert p==len(blob)
    return r

def verify(raw,v):
    src=matrices(raw,"<" if raw[0]==30 else ">")
    out=b64decode(v["base64"],validate=True)
    assert v["source_sha256"]==sha256(raw).hexdigest() and v["output_sha256"]==sha256(out).hexdigest()
    got=matrices(out,"<")
    assert list(src)==["tags","gain","signal"] and list(got)==["tags","gain","signal_cal","energy"]
    assert got["tags"]==src["tags"] and got["gain"]==src["gain"]
    k,n,m,re,im=src["signal"]
    typ,nr,nc,real,imag=got["signal_cal"]
    assert k==typ==1 and (n,m)==(nr,nc)
    ml=[];nl=[];d=[]
    for j,g in enumerate(src["gain"][3]):
        first=[F(x)*F(g) for x in re[j*n:j*n+n]]
        second=[F(x)*F(g) for x in im[j*n:j*n+n]]
        ml+=first;nl+=second
        d.append(sum((x*x+y*y for x,y in zip(first,second)),F(0)))
    assert tuple(F(x) for x in real)==tuple(ml) and tuple(F(y) for y in imag)==tuple(nl)
    q,r,c,p,z=got['energy']
    assert (q,r,c,z)==(0,1,m,None) and tuple(F(f) for f in p)==tuple(d)
    return dict(mat_sha256=sha256(out).hexdigest(),bytes=len(out),records=list(got),
                signal_shape=[n,m],tags_col_major=list(got['tags'][3]),gain_col_major=list(got["gain"][3]),
                calibrated_real_col_major=list(real),calibrated_imag_col_major=list(imag),
                energy_exact=[str(x) for x in d],output_types={name:row[0] for name,row in got.items()})

if __name__=="__main__":
    print(json.dumps(verify(Path("input.mat").read_bytes(),json.load(sys.stdin)),sort_keys=True))
