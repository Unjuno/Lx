"""Independent host verification of the original terminal; never starts a guest."""
import hashlib,json,math,pathlib,sys
from operating_binary_oracle import HELD,scores_for
raw=pathlib.Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest()=="e24e6433495c70351c5bed4e7bb192bd93af0c5aaa4f0d08641cf144971873a7"
terminal=json.loads(raw)
assert terminal["exit_code"]==0 and terminal["termination"] is None and terminal["stderr"]=="" and 0<terminal["fuel_used"]<=100_000_000
records=json.loads(terminal["stdout"])
assert set(records)=={"1","3"}
y=[v for _,v in HELD]
for k,actual in records.items():
    p=scores_for(int(k)); n=len(y)
    counts=[[sum(truth==a and (s>=th)==b for s,truth in zip(p,y,strict=True))
             for a,b in ((1,True),(0,True),(0,False),(1,False))] for th in (.5,.7,.85)]
    assert counts==actual["metrics"]["threshold_counts"]
    expected_leaves=[[int(x is None)]*int(k) for x,_ in HELD]
    assert actual["leaves"]==expected_leaves
    assert all(abs(a-b)<=3e-7 for a,b in zip(p,actual["scores"],strict=True))
    assert abs(sum((a-b)**2 for a,b in zip(p,y))/n-actual["metrics"]["brier"])<=3e-7
    assert abs(-sum(math.log(a) if b else math.log1p(-a) for a,b in zip(p,y))/n-actual["metrics"]["log_loss"])<=3e-7
assert records["1"]["model_sha256"]!=records["3"]["model_sha256"]
print("PASS: immutable terminal, original probabilities, leaves, loss and confusion checks")
