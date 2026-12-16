"""Actual upstream serial binary boosting at one and three rounds."""
import json,hashlib,math,sys
sys.path.insert(0,"/work")
import lx_lightgbm as native
from operating_binary_oracle import TRAIN,HELD,RATE,evaluate,scores_for
X=[[x] for x,_ in TRAIN];y=[y for _,y in TRAIN]; q=[[x] for x,_ in HELD]
def close(xs,ys):
    assert all(math.isclose(x,y,abs_tol=3e-7,rel_tol=0) for x,y in zip(xs,ys,strict=True))
out={}
for rounds in (1,3):
    model=native.train(X,y,objective="binary",num_boost_round=rounds,max_depth=1,learning_rate=RATE)
    actual=native.predict(model,q); close(actual,scores_for(rounds)); expected=evaluate(scores_for(rounds)); read=evaluate(actual)
    close([read["brier"],read["log_loss"]],[expected["brier"],expected["log_loss"]])
    assert read["threshold_counts"]==expected["threshold_counts"]
    leaves=native.predict(model,q,pred_leaf=True)
    assert all(len(z)==rounds for z in leaves) and len({tuple(z) for z in leaves})==2
    assert all((a==b)==((x is None)==(v is None)) for a,(x,_) in zip(leaves,HELD,strict=True)
                                               for b,(v,_) in zip(leaves,HELD,strict=True))
    saved=native.model_to_string(model); restored=native.model_from_string(saved)
    assert native.predict(restored,q)==actual and native.predict(restored,q,pred_leaf=True)==leaves
    out[str(rounds)]=dict(scores=actual,metrics=read,leaves=leaves,model_sha256=hashlib.sha256(saved.encode("ascii")).hexdigest())
assert out["1"]["model_sha256"]!=out["3"]["model_sha256"]
print(json.dumps(out,sort_keys=True,separators=(",",":")))
