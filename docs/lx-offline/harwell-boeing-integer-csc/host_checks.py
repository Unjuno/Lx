import hashlib,io,json,random
from pathlib import Path
from scipy.io import hb_read
from fixture import fixture
from job import process
from oracle import verify

raw=fixture()
same=process(raw)
baseline=verify(raw,same)
stock=hb_read(io.StringIO(same["hb"]),spmatrix=False)
assert stock.format=="csc" and stock.dtype.kind=="i"
assert list(stock.indptr)==[0,2,2,4,6,8,8] and list(stock.indices)==[0,4,1,2,0,3,1,4]
assert list(stock.data)==[12,4,0,7,-12,36,12,-4]
R=random.Random(72)
total=0
for _ in range(36):
    cols=[]
    for c in range(6):
        rows=sorted(R.sample(range(1,6),R.randrange(5)))
        cols.append(tuple((r,R.randrange(-99,100)) for r in rows))
    if not any(cols): cols[0]=((3,0),)
    src=fixture(cols)
    got=process(src)
    total+=got["stored"]
    check=verify(src,got)
    actual=hb_read(io.StringIO(got["hb"]),spmatrix=False)
    assert actual.shape==(5,6) and actual.nnz==check["stored"]
lines=raw.decode().splitlines()
def line(i,s): return ("\n".join(lines[:i]+[s]+lines[i+1:])+"\n").encode()
bad=[b"",raw+b"\n",raw.replace(b"\n",b"\r\n"),raw[:-1],raw+b"A"*2501,
     line(0,lines[0]+"x"),line(1,lines[1][:-1]+"1"),line(2,"RSA"+lines[2][3:]),
     line(3,lines[3].replace("I4","I0",1)),line(4,"   0"+lines[4][4:]),
     line(6,"   9"+lines[6][4:]),line(6,lines[6][:4]+"   1"+lines[6][8:]),
     line(8,"9999"+lines[8][4:])]
for x in bad:
    try: process(x)
    except ValueError: continue
    raise AssertionError("unexpected accepted out-of-scope input")
print(json.dumps(dict(baseline=baseline,host_variations=36,host_values=total,refusals=len(bad),stock_readback=True),sort_keys=True,indent=2))
