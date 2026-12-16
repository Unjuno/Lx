"""Run independently: no train call, new and old exact saved models."""
import lx_lightgbm as lgb
workspace = "/work/"
wanted = json.loads(open(workspace+"expected.json",encoding="ascii").read())
packed = open(workspace+"model.z85","rb").read()
assert sha256(packed).hexdigest() == wanted["transfer_sha256"]
z = zlib.decompressobj()
data = z.decompress(base64.b85decode(packed),65537)
assert 0 < len(data) <= 65536 and z.eof and not z.unused_data and not z.unconsumed_tail
assert sha256(data).hexdigest() == wanted["model_sha256"]
b = lgb.model_from_string(data.decode("ascii"))
x,y = matrices(workspace+"binary-holdout.csv",BIN_HOLDOUT,77,4,True)
score, leaf, proof = proofs(lgb,b,x,y)
err, nan_visits = compare_text(data.decode("ascii"),x,score,leaf)
for name in ("score_sha256","leaf_sha256","auc","accuracy","logloss","prior_logloss","confusion","splits","trees"):
    assert proof[name] == wanted[name], name
assert all(math.isclose(u,v,rel_tol=1e-5,abs_tol=1e-8) for u,v in zip(proof["gain"],wanted["gain"],strict=True))
old = open(workspace+"regression-model.txt","rb").read()
assert sha256(old).hexdigest() == REG_MODEL
rx,_ = matrices(workspace+"penguins-heldout.csv",REG_HOLDOUT,69,3)
r = lgb.model_from_string(old.decode("ascii"))
regression = original_regression(lgb,r,rx)
assert regression == wanted["regression"]
assert nan_visits == wanted["real_nan_visits"] and lgb.model_to_string(b)
print(json.dumps({"phase":"reload",**proof,"model_sha256":sha256(data).hexdigest(),"regression":regression,
                  "real_nan_visits":nan_visits,"max_tree_oracle_error":err},separators=(",",":")))
