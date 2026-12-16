"""Exercise varied joins and typed tampering using the actual job core and native oracle."""
from copy import deepcopy
import json
from pathlib import Path
import random
import tempfile

from job import analyze,request
from make_fixture import FILL,create
from oracle import audit

HERE=Path(__file__).resolve().parent
REQ=(HERE/"request.json").read_bytes()


def main():
    raw=tuple((HERE/k).read_bytes() for k in ("left.nc","right.nc"))+(REQ,)
    baseline=analyze(*raw)
    verified=audit(baseline,*raw)
    count=cells=rejects=0
    maximum=0
    r=random.Random(119)
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        checks=[]
        for j in range(20):
            row_pool=r.sample(range(-100,101),6)
            col_pool=r.sample(range(-100,101),8)
            first=[]
            for k in range(2):
                rows=r.sample(row_pool,6 if j==0 else r.randint(1,6))
                cols=r.sample(col_pool,8 if j==0 else r.randint(1,8))
                values=[[r.choice((FILL,FILL,0,5,-9,2147483647,-2147483648)) for _ in cols] for _ in rows]
                dest=root/f"{j}-{k}.nc"
                create(dest,rows,cols,values,compress=(j+k)%2==0,units=b"W" if j%2==0 else None)
                first.append(dest.read_bytes())
            got=analyze(*first,REQ)
            audit_result=audit(got,*first,REQ)
            backwards=analyze(*first[::-1],REQ)
            audit(backwards,*first[::-1],REQ)
            assert backwards["axes"]==got["axes"]
            assert backwards["combined"]==got["combined"] and backwards["conflicts"]==got["conflicts"]
            cells+=2*audit_result["cells"]
            count+=2
            maximum=max(maximum,len(json.dumps(got,separators=(",",":")).encode()))
        for j,(opts,expected) in enumerate((
                (dict(units=b"V"),"source units differ"),
                (dict(flip=True),"dimension order"),
                (dict(cols=list(range(9)), values=[[0]*9 for _ in range(5)]),"dimension order"),
                (dict(scale=True),"unsupported coordinate"),
                (dict(rows=[1]*5),"duplicate source"),
                (dict(fill=None),"Int32 _FillValue"),
                (dict(rows=list(range(5)),cols=[200+y for y in range(7)]),"union coordinate bound"))):
            dest=root/f"reject-{j}.nc"
            create(dest,**opts)
            try:
                analyze(raw[0],dest.read_bytes(),REQ)
            except ValueError as exc:
                assert expected in str(exc),(expected,str(exc))
                rejects+=1
            else:
                raise AssertionError(opts)
    for candidate in (b" " * 1025,b"[]",b"{}",b'{"row":"station","row":"station","column":"minute","variable":"flux"}',
                      b'{"row":"station","column":"station","variable":"flux"}'):
        try:
            request(candidate)
        except ValueError:
            rejects+=1
        else:
            raise AssertionError(candidate)
    for key,index,value in (("left_state",0,"VVMV"),("right_state",0,"AVAV"),("conflicts",0,"...."),
                            ("left",0,[3.0,1,None,None]),("combined",0,[3,99,None,5]),
                            ("combined",0,[3,None,0,5]),("right",0,[None,1,None,5])):
        edited=deepcopy(baseline)
        edited[key][index]=value
        try:
            audit(edited,*raw)
        except ValueError:
            rejects+=1
        else:
            raise AssertionError(key)
    print(json.dumps(dict(baseline=baseline,verified=verified,host_joins=count,host_cells=cells,
                          negative_rejects=rejects,max_result_bytes=maximum),sort_keys=True))


if __name__=="__main__":
    main()
