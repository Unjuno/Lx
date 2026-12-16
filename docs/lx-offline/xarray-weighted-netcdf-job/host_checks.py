"""Native/host interoperability, edge cases, and edited-result refusal."""
from copy import deepcopy
import json
from pathlib import Path
import random
import tempfile

from make_fixture import create,FILL
from oracle import audit
from job import analyze,request

R=Path(__file__).resolve().parent
Q=(R/"request.json").read_bytes()
J=json.loads(Q)
def payload(record):
    return json.dumps(record).encode()


def main():
    path=R/"fixture.nc"
    baseline=analyze(path.read_bytes(),Q)
    canonical=audit(baseline,path.read_bytes(),Q)
    rng=random.Random(607)
    good=0
    failures=0
    cells=0
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp)/"variant.nc"
        for i in range(24):
            t=Path(tmp)/f"variant-{i}.nc"
            a,b=rng.randint(1,12),rng.randint(1,16)
            rr=rng.sample(range(-100,100),a)
            cc=rng.sample(range(-100,100),b)
            matrix=[[FILL if rng.random()<0.35 else rng.choice([-2147483648,2147483647,rng.randrange(-5000,5000)])
                     for _ in cc] for _ in rr]
            create(t,rr,cc,matrix,compress=bool(i%2),units=None if i%3==0 else b"W")
            config=dict(J,rows=rng.sample(rr,min(a,4)),labels=rng.sample(cc,min(b,6)))
            config["weights"]=rng.choices([1,3,17,101,999981,1000000],k=len(config["rows"]))
            raw,tq=t.read_bytes(),payload(config)
            data=analyze(raw,tq)
            cells+=audit(data,raw,tq)["selected_cells"]
            good+=1
        for j,kwargs in enumerate((dict(scale=True),dict(flip=True),dict(units=b"<tag>"),
                       dict(rows=[1]*5),dict(cols=[1]*7),dict(fill=None))):
            t=Path(tmp)/f"invalid-{j}.nc"
            create(t,**kwargs)
            try:
                analyze(t.read_bytes(),Q)
            except (ValueError,KeyError):
                failures+=1
            else:
                raise AssertionError(kwargs)
    for item in (b"{}",b"[]",b'{"dimension":"x","dimension":"y"}',b" "*2049,
                payload(dict(J,rows=[900,900,42])),payload(dict(J,weights=[0,2,1])),
                payload(dict(J,weights=[1,True,1])),payload(dict(J,weights=[1.0,1,1])),
                payload(dict(J,variable="../flux")),payload(dict(J,labels=list(range(7))))):
        try:
            request(item)
        except ValueError:
            failures+=1
        else:
            raise AssertionError(item)
    for key,index,value in (("numerator",0,0),("denominator",0,1),("mean",0,0.0),
                            ("mean",1,1.0),("count",0,False),("count",1,3.0),
                            ("selected",0,[0]*5)):
        altered=deepcopy(baseline)
        altered[key][index]=value
        try:
            audit(altered,path.read_bytes(),Q)
        except AssertionError:
            failures+=1
        else:
            raise AssertionError(key)
    print(json.dumps(dict(canonical=canonical,host_generated=good,host_cells=cells,
                          negative_rejects=failures,baseline=baseline),sort_keys=True))


if __name__=="__main__":
    main()
