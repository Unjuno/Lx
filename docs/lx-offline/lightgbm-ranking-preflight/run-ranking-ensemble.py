"""One scoped guest, comparing 1 and 4 genuine upstream LambdaRank rounds."""
import base64,hashlib,json,sys,zlib
sys.path.insert(0,"/work")
import lx_lightgbm as native
import ranking_ensemble_fixture as f
import ranking_table as t
from ranking_ensemble_oracle import parse,score
raw=f.fit_table(); columns,train,held=t.work(raw)
X,y,groups,_=train; results={}
for rounds in (1,4):
    handle=native.train(X,y,group=groups,objective="lambdarank",max_depth=1,num_boost_round=rounds,learning_rate=.25)
    saved=native.model_to_string(handle).encode("ascii")
    model=parse(saved)
    trees=model[1]
    assert len(trees)==rounds and all(len(q[-1])==2 for q in trees)
    ref,leaves=score(model,held[0])
    actual=native.predict(handle,held[0])
    leaf_actual=native.predict(handle,held[0],pred_leaf=True)
    assert leaves==leaf_actual and all(abs(a-b)<=5e-13 for a,b in zip(ref,actual,strict=True))
    results[str(rounds)]=dict(tree_count=len(trees),model_sha256=hashlib.sha256(saved).hexdigest(),
                              model=base64.b64encode(zlib.compress(saved,9)).decode("ascii"),
                              metrics=f.assess(held,actual,leaf_actual,len(trees)))
assert results["1"]["model_sha256"]!=results["4"]["model_sha256"]
assert results["1"]["metrics"]["queries"][0]["scores"]!=results["4"]["metrics"]["queries"][0]["scores"]
out=json.dumps(dict(table_sha256=t.sha(raw),results=results),sort_keys=True,separators=(",",":"))
if len(out.encode("ascii"))>3950:raise ValueError("result does not fit bounded stdout")
print(out)
