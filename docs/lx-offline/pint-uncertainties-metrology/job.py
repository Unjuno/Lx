"""Mix known length units with shared and independent metrology errors."""
import sys,json,math,re
from hashlib import sha256
from zipfile import ZipFile
import pint
import uncertainties as unc
from uncertainties.core import to_affine_scalar

UNITS={"mm":"millimeter","cm":"centimeter","in":"inch","um":"micrometer"}
NAME=re.compile("[A-Z][A-Z0-9]{0,5}")
GROUP=re.compile("[a-z][a-z0-9]{0,7}")

def need(ok,msg):
    if not ok:raise ValueError(msg)

def distinct(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,"duplicate JSON key")
        d[k]=v
    return d

def source(raw):
    need(0<len(raw)<=2048,"data bounds")
    model=json.loads(raw,object_pairs_hook=distinct)
    need(type(model)is dict and set(model)=={"systematics_um","observations"},"schema")
    s=model["systematics_um"];rows=model["observations"]
    need(type(s)is dict and len(s)<=6 and all(GROUP.fullmatch(k) and type(v)is int and 0<=v<=100000 for k,v in s.items()),"shared error amplitudes")
    need(type(rows)is list and 2<=len(rows)<=6,"observation count")
    ids=set()
    for r in rows:
        need(type(r)is dict and set(r)=={"id","value","unit","sigma","group"},"observation keys")
        k=r["id"]; u=r["unit"]; g=r["group"]
        need(type(k)is str and NAME.fullmatch(k) and k not in ids and type(u)is str and u in UNITS and
             (g is None or type(g)is str and g in s),"observation identity")
        need(type(r["value"])is int and 0<=r["value"]<=1000000 and type(r["sigma"])is int and 0<=r["sigma"]<=100000,"observation numbers")
        ids.add(k)
    return s,rows

def fixed(v):
    q=round(v)
    need(math.isfinite(v) and abs(v-q)<=0.02,"value not on integer result grid")
    return q

def run_bound(raw):
    terms,rows=source(raw)
    need(pint.__version__=="0.25.2" and unc.__version__=="3.2.3","unexpected package versions")
    need(sys.platform!="wasi" or all("python315.zip/" in m.__file__ for m in (pint,unc)),"unexpected module origins")
    units=pint.UnitRegistry(cache_folder=None)
    Q=units.Quantity
    systematic={name:(unc.ufloat(0,scale,tag=name) if scale else 0) for name,scale in terms.items()}
    measured=[]; independent=[]
    for r in rows:
        scale=Q(r["sigma"],UNITS[r["unit"]]).to("micrometer").magnitude
        need(scale<=100000,"SI independent amplitude limit")
        q=unc.ufloat(r["value"],r["sigma"],tag=r["id"]) if r["sigma"] else float(r["value"])
        z=Q(q,UNITS[r["unit"]]).to("micrometer").magnitude
        measured.append(z+systematic.get(r["group"],0))
        independent.append(fixed(scale))
    # uncertainties.covariance_matrix needs AffineScalarFunc objects for constants.
    measured=[to_affine_scalar(v) for v in measured]
    n=len(rows)
    xs=measured+[measured[0]-measured[1],sum(measured)/n]
    C=unc.covariance_matrix(xs)
    return dict(input_sha256=sha256(raw).hexdigest(),unit="micrometer",
                labels=[r["id"] for r in rows]+["contrast_first_minus_second","mean"],
                observation_count=n,nominal_scale=n,covariance_scale=n*n,
                nominal=[fixed(x.nominal_value*n) for x in xs],
                covariance=[[fixed(v*n*n) for v in row] for row in C],independent_sigma_um=independent)

def run(path):
    with ZipFile(path) as z,z.open("metrology.json") as f:
        raw=f.read(2049);need(not f.read(1),"input envelope")
    result=json.dumps(run_bound(raw),sort_keys=True,separators=(",",":"))
    need(len(result.encode('ascii'))+1<=4000,"output envelope")
    print(result)
if __name__=="__main__":run("/work/project.zip")
