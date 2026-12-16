"""Run once: genuine classification, missing-only check, and regression refit."""
import sys
import lx_lightgbm as lgb

assert lgb.__spec__.origin == "built-in" and "lx_lightgbm" in sys.builtin_module_names
workspace = "/work/"
train_x, train_y = matrices(workspace+"binary-train.csv",BIN_TRAIN,256,4,True)
held_x, held_y = matrices(workspace+"binary-holdout.csv",BIN_HOLDOUT,77,4,True)
missing_rows = [i for i,row in enumerate(held_x) if None in row]
assert len(missing_rows) == 5
b = lgb.train(train_x, train_y, objective="binary",
              num_boost_round=6,max_depth=3,learning_rate=0.3)
model = lgb.model_to_string(b)
score, leaf, proof = proofs(lgb,b,held_x,held_y)
max_err, real_visits = compare_text(model,held_x,score,leaf)
assert proof["auc"] >= 0.80 and proof["accuracy"] >= 0.73
assert proof["logloss"] <= 0.9 * proof["prior_logloss"]

# Prove natural LightGBM NaN routing, not merely removal/imputation. The
# positive class on this separable fixture is exactly the missing values.
q = lgb.train([[None],[float("nan")],[None],[float("nan")],[-1],[-.25],[0],[.25],[1]],
              [1,1,1,1,0,0,0,0,0],objective="binary")
x = [[None],[float("nan")],[0],[-.5],[.5]]
p = lgb.predict(q,x)
leaf_q = lgb.predict(q,x,pred_leaf=True)
q_text = lgb.model_to_string(q)
_, synthetic_missing_visits = compare_text(q_text,x,p,leaf_q)
assert p[0] == p[1] and p[0] > 0.5 > p[2]
# At zero margin, logistic gradients are +/-0.5 with Hessian 0.25:
# pure class leaves take one Newton step to +/-2 before sigmoid.
assert abs(p[0]-stable_prob(2.0)) <= 1e-8 and abs(p[2]-stable_prob(-2.0)) <= 1e-8
assert p[2] == p[3] == p[4] and synthetic_missing_visits == 2
assert lgb.predict(lgb.model_from_string(q_text),x) == p

# Existing regression was not loosened, switched or otherwise changed.
rx, ry = matrices(workspace+"penguins-train.csv",REG_TRAIN,273,3)
hx, _ = matrices(workspace+"penguins-heldout.csv",REG_HOLDOUT,69,3)
r = lgb.train(rx,ry,num_boost_round=8,max_depth=3,learning_rate=0.3)
regression = original_regression(lgb,r,hx)
assert sha256(lgb.model_to_string(r).encode("ascii")).hexdigest() == REG_MODEL

def must_reject(fn, exc):
    try:
        fn()
    except exc:
        return
    raise AssertionError("unsupported operation accepted")
T = [[0],[1],[2],[3]]
v = [0,0,1,1]
must_reject(lambda:lgb.train(T,v,objective="multiclass"),ValueError)
must_reject(lambda:lgb.train(T,[0,0,1,.5],objective="binary"),ValueError)
must_reject(lambda:lgb.train(T,[0,0,0,0],objective="binary"),ValueError)
must_reject(lambda:lgb.train(T,[1,1,1,1],objective="binary"),ValueError)
must_reject(lambda:lgb.train(T,[0,0,1,float("nan")],objective="binary"),ValueError)
must_reject(lambda:lgb.train(T,[0,0,1,None],objective="binary"),TypeError)
must_reject(lambda:lgb.train([[None],[1],[2],[3]],v),TypeError)
must_reject(lambda:lgb.train([[float("nan")],[1],[2],[3]],v),ValueError)
must_reject(lambda:lgb.predict(q,[[float("inf")]]),ValueError)
must_reject(lambda:lgb.predict(q,[["NA"]]),TypeError)
must_reject(lambda:lgb.model_from_string(model.replace("objective=binary sigmoid:1","objective=binary sigmoid:2",1)),ValueError)
must_reject(lambda:lgb.model_from_string(model.replace("num_class=1","num_class=2",1)),ValueError)
must_reject(lambda:lgb.model_from_string(model+"parser:\nrefused\n"),ValueError)

model_bytes = model.encode("ascii")
transfer = base64.b85encode(zlib.compress(model_bytes,9)).decode("ascii")
record = {"phase":"fit",**proof,"model_bytes":len(model_bytes),"model_sha256":sha256(model_bytes).hexdigest(),
          "missing_rows":len(missing_rows),"real_nan_visits":real_visits,"synthetic_nan_visits":synthetic_missing_visits,
          "max_tree_oracle_error":max_err,"negative_count":13,"regression":regression,
          "model_z85":transfer}
print(json.dumps(record,separators=(",",":")))
