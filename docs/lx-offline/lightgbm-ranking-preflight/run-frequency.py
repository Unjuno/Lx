"""Native weighted frequency compression versus explicit rows and weight rescaling."""
import hashlib,json,math,sys
sys.path.insert(0,"/work")
import lx_lightgbm as native
from frequency_oracle import TABLE,HELD,expand,oracle
def close(a,b):
    assert all(math.isclose(x,y,abs_tol=2e-7,rel_tol=1e-6) for x,y in zip(a,b,strict=True)),(a,b)
def run(rows,weighted):
    kw={"sample_weight":[w for _,_,w in rows]} if weighted else {}
    model=native.train([list(x) for x,_,_ in rows],[y for _,y,_ in rows],**kw)
    held=[list(x) for x in HELD]
    scores=native.predict(model,held); leaves=native.predict(model,held,pred_leaf=True)
    target=oracle(rows)
    close(scores,target["scores"])
    assert leaves==[[i] for i in target["partition"]]
    gain=native.feature_importance(model,gain=True)
    close(gain,[target["gain"],0])
    assert native.feature_importance(model,gain=False)==[1.,0.]
    raw=native.model_to_string(model)
    again=native.model_from_string(raw)
    assert native.predict(again,held)==scores and native.predict(again,held,pred_leaf=True)==leaves
    return dict(scores=scores,leaves=leaves,gain=gain,sha256=hashlib.sha256(raw.encode("ascii")).hexdigest())
a=run(TABLE,True); b=run(expand(),False); c=run([(x,y,4*w) for x,y,w in TABLE],True)
close(a["scores"],b["scores"]);close(a["scores"],c["scores"]);close(a["gain"],b["gain"]);close([4*x for x in a["gain"]],c["gain"])
print(json.dumps(dict(compressed=a,expanded=b,scaled=c,compressed_rows=len(TABLE),expanded_rows=len(expand())),sort_keys=True,separators=(",",":")))
