"""Compare an actual reload terminal to the independently verified exact fit."""
import hashlib,json,math,pathlib,subprocess,sys
fit,reload=(pathlib.Path(p) for p in sys.argv[1:])
raw=fit.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="1f55bc8c85e9c31562a1c3a3bd36acbc4eb6a5d2565b7ce0bb37bd91a6ea0e3a"
subprocess.run([sys.executable,"-B",str(pathlib.Path(__file__).with_name("verify-ranking-ensemble.py")),str(fit)],check=True)
first=json.loads(json.loads(raw)["stdout"]); terminal=json.loads(reload.read_bytes())
assert terminal["exit_code"]==0 and terminal["termination"] is None and terminal["stderr"]==""
assert 0<terminal["fuel_used"]<=100_000_000
fresh=json.loads(terminal["stdout"])
assert fresh["training_calls"]==0 and fresh["table_sha256"]==first["table_sha256"]
assert set(fresh["results"])=={"1","4"}
for r, value in fresh["results"].items():
    old=first["results"][r]
    assert value["model_sha256"]==old["model_sha256"] and value["tree_count"]==old["tree_count"]==int(r)
    a,b=value["metrics"],old["metrics"]
    assert math.isclose(a["mean_ndcg"],b["mean_ndcg"],abs_tol=3e-16,rel_tol=0)
    for p,q in zip(a["queries"],b["queries"],strict=True):
        assert (p["id"],p["leaves"],p["rank"])==(q["id"],q["leaves"],q["rank"])
        assert math.isclose(p["ndcg"],q["ndcg"],abs_tol=3e-16,rel_tol=0)
        assert all(abs(x-y)<=5e-13 for x,y in zip(p["scores"],q["scores"],strict=True))
print("Fresh reload independently matches authenticated fit for both ensembles.")
