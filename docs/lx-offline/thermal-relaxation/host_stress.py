"""Host-only checks for the supported thermal fit envelope; no guest calls."""
import json
from math import exp
from pathlib import Path

from verify_workload import check_results
from workload import read_workload, solve


def stress_cases():
    specs=[
        ("slow-exponential",21,30,.024,10,.1,0,18),
        ("fast-exponential",-8,2,1.3,10,.03,0,24),
        ("shifted-time-origin",400,17,.61,3,.2,940000,19),
        ("max-sample-count",1,23,.42,12,.15,0,30),
        ("wide-noise-covariance",12,19,.48,8,.8,0,14),
    ]
    for name,offset,amplitude,rate,span,sigma,origin,n in specs:
        rows=[]
        for i in range(n):
            dt=span*i/(n-1)
            sd=sigma*(.9+.05*(i%5))
            reading=offset+amplitude*exp(-rate*dt)+sd*(.25 if i%3==0 else -.12)
            rows.append([round(dt+origin,8),round(reading,8),round(sd,8)])
        yield {"id":name,"observations":rows,"decay_span_bounds":[.05,20]}
    clipped=json.loads(Path(__file__).with_name("example.json").read_text())["cases"][0]
    clipped.update(id="both-profile-ends-censored",decay_span_bounds=[4.85,5.25])
    yield clipped


def main():
    records=[]
    for item in stress_cases():
        data=read_workload(json.dumps({"schema":1,"cases":[item]}).encode())
        solved=solve(data)
        proof=check_results(data,solved)["cases"][0]
        row=solved["cases"][0]
        if item["id"]=="both-profile-ends-censored" and row["profile95_rate"]!=[None,None]:
            raise ValueError("two unset confidence sides required")
        records.append({"id":item["id"],"fit_rate":row["parameters"]["decay_rate"],
                        "interval":row["profile95_rate"],"observations":len(item["observations"]),
                        "reference":proof})
    print(json.dumps({"scope":"Host SciPy/multiprecision, no guest","cases":records},indent=2))


if __name__=="__main__":
    main()
