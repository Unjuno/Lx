"""Stdlib-only fixed-column verifier; never imports the job or SciPy."""
import hashlib,json,re,sys
from pathlib import Path

def parse(text):
    title,counts,header,formats,*lines=text.splitlines()
    assert len(title)==80 and header[:3]=="IUA"
    assert len(counts) in (56,70)
    if len(counts)==70: assert int(counts[56:])==0
    sizes=[int(counts[i:i+14]) for i in range(0,56,14)]
    r,c,nnz,elt=[int(header[i:i+14]) for i in range(14,70,14)]
    assert elt==0 and len(lines)==sizes[0]==sum(sizes[1:])
    data=[]; cursor=0
    fs=formats.split()
    assert len(fs)==3
    for n,spec,num in zip(sizes[1:],fs,(c+1,nnz,nnz),strict=True):
        repeat,width=map(int,re.fullmatch(r"\(([0-9]+)I([0-9]+)\)",spec).groups())
        assert n==(num+repeat-1)//repeat
        values=[]
        for line in lines[cursor:cursor+n]:
            count=min(num-len(values),repeat)
            assert len(line)==count*width
            values.extend(int(line[i*width:(i+1)*width]) for i in range(count))
        data.append(values);cursor+=n
    ptr,idx,values=data
    columns=[list(zip(idx[left-1:right-1],values[left-1:right-1],strict=True)) for left,right in zip(ptr,ptr[1:])]
    assert ptr[0]==1 and ptr[-1]==nnz+1 and all(a<=b for a,b in zip(ptr,ptr[1:]))
    return title,(r,c),columns

def verify(raw,result):
    digest=lambda x:hashlib.sha256(x).hexdigest()
    title,shape,old=parse(raw.decode("ascii"))
    newtitle,newshape,new=parse(result["hb"])
    assert title==newtitle and shape==newshape==tuple(result["shape"])==(5,6)
    scale={1:2,2:-3,3:1,4:4,5:-2}
    expected=[[(r,v*scale[r]) for r,v in col] for col in old]
    assert new==expected
    pull=(11,-2,3,5,7,13)
    prod=[sum(w*v for col,w in zip(expected,pull,strict=True) for r,v in col if r==i) for i in range(1,6)]
    assert prod==result["product"]
    assert len([v for col in new for r,v in col])==result["stored"]
    assert len([v for col in new for r,v in col if v==0])==result["stored_zero"]
    hb=result["hb"].encode("ascii")
    assert (digest(raw),digest(hb))==(result["source_sha256"],result["output_sha256"])
    return dict(shape=list(shape),stored=result["stored"],stored_zero=result["stored_zero"],
                empty_columns=[i for i,col in enumerate(new,1) if not col],row_product=prod,
                bytes=len(hb),output_sha256=digest(hb))

if __name__=="__main__":
    print(json.dumps(verify(Path("input.hb").read_bytes(),json.load(sys.stdin)),sort_keys=True))
