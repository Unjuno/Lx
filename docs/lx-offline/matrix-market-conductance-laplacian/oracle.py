"""Independent Matrix Market token and integer energy reader; no NumPy/SciPy."""
from base64 import b64decode
from hashlib import sha256
import json,sys
from pathlib import Path

def parse(raw,expected_kind,metadata):
    text=raw.decode("ascii").splitlines()
    assert text[0].casefold().split()==["%%matrixmarket","matrix","coordinate","integer",expected_kind]
    head=[x[1:].strip() for x in text[1:] if x.startswith("%")]
    assert head==metadata
    contents=[x for x in text[1:] if not x.startswith("%")]
    n,m,k=map(int,contents[0].split())
    assert n==m and 1<=n<=48 and k==len(contents)-1
    rows=[tuple(map(int,x.split())) for x in contents[1:]]
    assert all(1<=r<=n and 1<=c<=m and v!=0 for r,c,v in rows)
    return n,rows

def verify(raw,record):
    binary=b64decode(record["matrix_base64"],validate=True)
    assert record["input_sha256"]==sha256(raw).hexdigest() and record["matrix_sha256"]==sha256(binary).hexdigest()
    n,edges=parse(raw,"symmetric",["weights=conductance-mS"])
    assert all(r>c and v>0 for r,c,v in edges)
    n2,entries=parse(binary,"general",["laplacian=degree-minus-adjacency","weights=conductance-mS"])
    assert n==n2 and n==record["n"] and len(entries)==record["output_nnz"]
    sparse={}; degrees=[0]*n
    for a,b,w in edges:
        sparse[a,b]=sparse.get((a,b),0)+w
        degrees[a-1]+=w
        degrees[b-1]+=w
    expected={}
    for (a,b),w in sparse.items():
        expected[a,b]=expected[b,a]=-w
    expected.update({(i,i):v for i,v in enumerate(degrees,1) if v})
    got={(a,b):w for a,b,w in entries}
    assert got==expected and len(got)==len(entries)
    assert record["degree"]==degrees and record["declared_edges"]==len(edges)
    assert record["logical_edges"]==len(sparse) and record["dtype"]=="int64"
    x={i:i*i%11-5 for i in range(1,n+1)}
    q=sum(v*x[i]*x[j] for (i,j),v in got.items())
    assert q==sum(w*(x[i]-x[j])**2 for (i,j),w in sparse.items())>=0
    return dict(nodes=n,raw_edges=len(edges),unique_edges=len(sparse),output_entries=len(entries),
                isolated=[i for i,v in enumerate(degrees,1) if not v],degree=degrees,energy=q,
                coordinate_file_sha256=sha256(binary).hexdigest(),bytes=len(binary))

if __name__=="__main__":
    print(json.dumps(verify(Path("input.mtx").read_bytes(),json.load(sys.stdin)),sort_keys=True))
