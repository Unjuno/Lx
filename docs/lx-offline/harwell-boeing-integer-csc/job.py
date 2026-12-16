"""Bound the fixed-width dialect before calling the original parser and writer."""
import hashlib, io, json, re
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from hbup.hb import HBInfo,hb_read,hb_write

SCALE=(2,-3,1,4,-2)
DRIVE=(11,-2,3,5,7,13)
def require(test):
    if not test:
        raise ValueError("unsupported bounded integer Harwell–Boeing input")

def guard(raw):
    require(0<len(raw)<=2500 and raw.endswith(b"\n"))
    text=raw.decode("ascii")
    require(all(c=="\n" or " "<=c<="~" for c in text))
    lines=text.splitlines()
    require(len(lines)>=7 and len(lines[0])==80 and len(lines[1])==70 and len(lines[2])==70)
    require(lines[2][:14]=="IUA"+" "*11 and lines[3].split()==["(4I4)"]*3)
    def ints(line,w):
        require(len(line)%w==0)
        fields=[line[i:i+w] for i in range(0,len(line),w)]
        require(all(re.fullmatch(r" *-?[0-9]+",c) for c in fields))
        return [int(c) for c in fields]
    allrows,pn,rn,vn,rhs=ints(lines[1],14)
    rows,cols,count,elt=ints(lines[2][14:],14)
    require((rows,cols)==(len(SCALE),len(DRIVE)) and 1<=count<=24 and rhs==elt==0)
    require((pn,rn,vn)==tuple((k+3)//4 for k in (cols+1,count,count))
            and allrows==pn+rn+vn and len(lines)==4+allrows)
    def read(start,n):
        block=lines[start:start+(n+3)//4]
        require([len(x) for x in block]==[16]*(len(block)-1)+[4*((n-1)%4+1)])
        return [x for ln in block for x in ints(ln,4)]
    ptr,idx,vals=read(4,cols+1),read(4+pn,count),read(4+pn+rn,count)
    require(ptr[0]==1 and ptr[-1]==count+1 and all(a<=b for a,b in zip(ptr,ptr[1:])))
    require(all(1<=x<=rows for x in idx) and all(abs(x)<=99 for x in vals))
    require(all((s:=idx[a-1:b-1])==sorted(set(s)) for a,b in zip(ptr,ptr[1:])))
    return text

def process(raw):
    text=guard(raw)
    hb_info=HBInfo.from_file(io.StringIO(text))
    mat=hb_read(io.StringIO(text),spmatrix=False)
    if mat.dtype.kind!="i" or not mat.has_canonical_format:
        raise ValueError("original reader lost canonical integer CSC")
    scaled=mat.copy()
    scaled.data *= np.asarray(SCALE,dtype=np.int64)[scaled.indices]
    result=(scaled @ np.array(DRIVE,dtype=np.int64)).tolist()
    result_io=io.StringIO()
    info=HBInfo.from_data(scaled,title=hb_info.title,key=hb_info.key)
    hb_write(result_io,scaled,hb_info=info)
    output=result_io.getvalue()
    rebuilt=hb_read(io.StringIO(output),spmatrix=False)
    for key in ("data","indptr","indices"):
        if not np.array_equal(getattr(rebuilt,key),getattr(scaled,key)):
            raise ValueError("original readback mismatch")
    if rebuilt.shape!=scaled.shape or rebuilt.dtype.kind!="i":
        raise ValueError("original readback lost shape or type")
    return dict(source_sha256=hashlib.sha256(raw).hexdigest(),output_sha256=hashlib.sha256(output.encode()).hexdigest(),
                shape=list(mat.shape),stored=mat.nnz,stored_zero=int(np.sum(mat.data==0)),product=result,hb=output)

if __name__=="__main__":
    if Path("/work/project.zip").is_file():
        with ZipFile("/work/project.zip") as f:
            with f.open("source.txt") as stream:
                raw=stream.read(2501)
    else:
        raw=Path("input.hb").read_bytes()
    print(json.dumps(process(raw),sort_keys=True,separators=(",",":")))
