"""Host-only mathematical and model-text verification; never starts a guest."""
import argparse,base64,hashlib,json,math,zlib
from pathlib import Path
from oracle_rank import expected, PROFILES, HELD, ndcg
from check_model_rank import stump
p=argparse.ArgumentParser()
p.add_argument("terminal",type=Path)
p.add_argument("--existing-models",type=Path)
p.add_argument("--extract-to",type=Path)
a=p.parse_args()
assert bool(a.existing_models)!=bool(a.extract_to)
d=json.loads(a.terminal.read_bytes())
assert d["exit_code"]==0 and d["stderr"]=="" and d["termination"] is None
assert 0<d["fuel_used"]<=(100000000 if a.existing_models else 130000000)
guest=json.loads(d["stdout"])
assert set(guest)=={"models","results"} and set(guest["results"])==set(PROFILES)
assert set(guest["models"])==(set() if a.existing_models else set(PROFILES))
want=expected();Models={}
for group in PROFILES:
 row=guest["results"][group]
 if a.existing_models:
  model=(a.existing_models/(group+".txt")).read_bytes()
 else:
  z=zlib.decompressobj()
  model=z.decompress(base64.b64decode(guest["models"][group],validate=True),8193)
  assert z.eof and not z.unused_data and not z.unconsumed_tail
 assert 0<len(model)<=8192
 digest=hashlib.sha256(model).hexdigest()
 assert row["sha256"]==digest
 values=[stump(model.decode("ascii"),i) for i in (0,1)]
 assert len(row["scores"])==2 and row["leaves"]==[[0],[1]]
 assert all(math.isclose(x,y,abs_tol=5e-4,rel_tol=0) for x,y in zip(values,want[group]["scores"]))
 assert values==row["scores"]
 metrics=[ndcg(list(q),dict(enumerate(values))) for q in HELD]
 assert metrics==row["ndcg_heldout"]==want[group]["ndcg_heldout"]
 Models[group]=model
assert Models["pairs"]!=Models["merged"]
if a.extract_to:
 a.extract_to.mkdir(mode=0o700)
 for key,raw in Models.items():
  with (a.extract_to/(key+".txt")).open("xb") as f:f.write(raw)
print(json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in Models.items()},sort_keys=True))
