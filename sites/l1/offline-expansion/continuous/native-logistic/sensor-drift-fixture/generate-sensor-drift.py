"""Deterministic simulated sensor drift, no real or partner data."""
from decimal import Decimal as D, localcontext
import json

SEED=0x22419A65
DEN=512
C=0.75
NAMES=("flow","pressure_proxy","temperature_delta","sensor_age_drift","vibration","pulse_stability")

class PRNG:
    def __init__(self,seed):
        self.state=seed
    def next_u32(self):
        self.state=(1664525*self.state+1013904223)&0xffffffff
        return self.state
    def centered_high_byte(self):
        return (self.next_u32()>>24)-128

def generate():
    rng=PRNG(SEED)
    groups=[{"x":[],"y":[],"batch":[]},{"x":[],"y":[],"batch":[]}]
    with localcontext() as ctx:
        ctx.prec=60
        slopes=tuple(map(D,("1.50","-0.875","0.90","0.50","-0.45","0.65")))
        for batch in range(16):
            out=groups[int(batch>=12)]
            for _ in range(16):
                u=tuple(rng.centered_high_byte() for _ in range(6))
                numerators=(4*u[0],3*u[0]+2*u[1],4*u[2],64*(batch-6)+2*u[3],4*u[4],4*u[5])
                z=tuple(D(v)/DEN for v in numerators)
                # Interaction and alternating nuisance term intentionally not fit.
                linear=D("-0.75")+sum(a*b for a,b in zip(slopes,z,strict=True))
                score=linear+D("0.35")*z[0]*z[2]+(D("-0.12") if batch%2 else D("0.12"))
                p=1/(1+(-score).exp())
                draw=(D(rng.next_u32())+D("0.5"))/D(2**32)
                assert abs(p-draw)>D("1e-14")
                out["x"].append([v/DEN for v in numerators])
                out["y"].append(int(draw<p))
                out["batch"].append(batch)
    return {
      "schema":"lx.synthetic-sensor-drift-binary-logistic.v1",
      "seed":SEED,"number_of_rows_by_split":[192,64],"feature_names":NAMES,
      "solver":{"name":"lbfgs","C":C,"fit_intercept":True,"tol":1e-10,"max_iter":80},
      "train":groups[0],"heldout":groups[1],
    }

if __name__=="__main__":
    print(json.dumps(generate(),sort_keys=True,separators=(",",":"),allow_nan=False))
