"""Actual LightGBM binary probabilities scored by a deterministic cohort holdout."""
import hashlib,json,math,sys
sys.path.insert(0,"/work")
import lx_lightgbm as native
from shift_auc_oracle import TRAIN,COHORTS,pair_auc,reference
model=native.train([[x] for x,_ in TRAIN],[y for _,y in TRAIN],objective="binary",
                   num_boost_round=3,max_depth=1,learning_rate=.25)
combined=sum(COHORTS.values(),[]); features=[[x] for x,_ in combined]; labels=[y for _,y in combined]
probs=native.predict(model,features)
assert all(math.isfinite(p) and 0<=p<=1 for p in probs)
assert probs[0]<.5<probs[2]
assert all(p==(probs[2] if x is None else probs[0]) for p,(x,_) in zip(probs,combined,strict=True))
n=len(COHORTS["stable"])
observed={"stable":pair_auc(probs[:n],labels[:n]),"shifted":pair_auc(probs[n:],labels[n:]),
          "pooled":pair_auc(probs,labels)}
assert observed==reference()
pooled_gate=observed["pooled"]>=.70
cohort_gate=min(observed["stable"],observed["shifted"])>=.65
assert pooled_gate and not cohort_gate
saved=native.model_to_string(model)
assert native.predict(native.model_from_string(saved),features)==probs
print(json.dumps(dict(auc={key:str(value) for key,value in observed.items()},pooled_gate=pooled_gate,
                      cohort_gate=cohort_gate,n_stable=n,n_shifted=len(combined)-n,
                      scores=probs,model_sha256=hashlib.sha256(saved.encode("ascii")).hexdigest()),
                 sort_keys=True,separators=(",",":")))
