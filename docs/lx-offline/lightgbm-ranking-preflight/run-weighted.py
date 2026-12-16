"""One bounded guest: genuine weight perturbation and existing native objectives."""
import hashlib,json,math,sys
sys.path.insert(0,"/work")
import lx_lightgbm as native
import weighted_regression_oracle as oracle
from weighted_rank_baseline import ROWS,PROFILES
train=[[x] for x in oracle.X]
held=[[x] for x in oracle.HELD]
def close(a,b,abs_tol=1e-10,rel_tol=0):
    assert all(math.isclose(x,y,abs_tol=abs_tol,rel_tol=rel_tol) for x,y in zip(a,b,strict=True)),(a,b)
def saved(m):return native.model_to_string(m)
def sha(s):return hashlib.sha256(s.encode("ascii")).hexdigest()
def fit(**kw):return native.train(train,list(oracle.Y),**kw)
def report(m,w):
    target=oracle.derive(w)
    scores=native.predict(m,held)
    close(scores,target["predict"])
    leaves=native.predict(m,held,pred_leaf=True)
    assert len({tuple(x) for x in leaves})==2
    assert all((p==q)==(l==r) for p,l in zip(leaves,target["ordinal_leaves"],strict=True)
                                     for q,r in zip(leaves,target["ordinal_leaves"],strict=True))
    gain=native.feature_importance(m,gain=True)
    close(gain,[target["gain"]],abs_tol=1e-8,rel_tol=1e-6)
    assert native.feature_importance(m,gain=False)==[1]
    model=saved(m)
    again=native.model_from_string(model)
    assert native.predict(again,held)==scores and native.predict(again,held,pred_leaf=True)==leaves
    return dict(scores=scores,leaves=leaves,gain=gain,sha256=sha(model),reload=True)
base=fit()
summaries={"unweighted":report(base,oracle.BASE),"weighted":report(fit(sample_weight=list(oracle.WEIGHTED)),oracle.WEIGHTED)}
assert summaries["unweighted"]["sha256"]!=summaries["weighted"]["sha256"]
assert saved(fit(sample_weight=None))==saved(base)
assert native.predict(fit(sample_weight=list(oracle.BASE)),held)==summaries["unweighted"]["scores"]
def refuse(x,y,**kw):
    try:native.train(x,y,**kw)
    except (ValueError,TypeError):return
    raise AssertionError("invalid sample_weight accepted")
for bad in ([1]*5,[1]*7,"111111",[1]*5+[True],[1]*5+[None],[1]*5+[0],[1]*5+[-1],
            [1]*5+[float("inf")],[1]*5+[float("nan")],[1]*5+[1/2048],[1]*5+[2048]):
    refuse(train,list(oracle.Y),sample_weight=bad)
qx=[[float(x)] for x,_ in ROWS]
qy=[float(y) for _,y in ROWS]
rank_pins={"pairs":"b9fd95f5796e316589b7022319ebd296c4cb9f61ebe73a1ef9f0a360794f2120",
           "merged":"84514214135089d3c2083b2e5b03670c482795ecced1bff8441ccfa17f0d4031"}
rank={}
for kind, groups in PROFILES.items():
    m=native.train(qx,qy,objective="lambdarank",group=groups)
    rank[kind]=sha(saved(m));assert rank[kind]==rank_pins[kind]
refuse(qx,qy,objective="lambdarank",group=PROFILES["pairs"],sample_weight=[1]*len(qx))
bx=[[v] for v in (0.0,1.0,None,0.0,1.0,None,0.0,1.0,None,0.0,1.0,None)]
by=[0,0,1]*4
refuse(bx,by,objective="binary",sample_weight=[1]*len(bx))
bin_model=native.train(bx,by,objective="binary")
pred=native.predict(bin_model,[[0.0],[1.0],[None],[float("nan")]])
close(pred,[1/(1+math.exp(2))]*2+[1/(1+math.exp(-2))]*2)
assert native.predict(native.model_from_string(saved(bin_model)),[[0.0],[1.0],[None],[float("nan")]])==pred
print(json.dumps(dict(regression=summaries,unit_weight_prediction_parity=True,none_byte_parity=True,
                      rank_model_sha256=rank,binary_missing_scores=pred,invalid_weight_refusals=13),
                 sort_keys=True,separators=(",",":")))
