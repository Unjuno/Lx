"""Compare fresh WASI reload output with the authenticated prior fit and math oracle."""
import argparse,hashlib,json,math
from pathlib import Path
from oracle_rank import expected
from check_model_rank import stump
P=dict(table="79d3aac4cbe342086e6455f4ddb094b70b704f801184741ca09d027080184379",
       model="84514214135089d3c2083b2e5b03670c482795ecced1bff8441ccfa17f0d4031",manifest="760df254b8d3f174719aca1a77c66c61cb610fb84999cde517e4dfbb15cd575a",fit="a0275d90d8b50432953743b6366eb157230290886dbd02c720de4e7c0993254a")
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(path,key):
    raw=path.read_bytes()
    if sha(raw)!=P[key]:raise ValueError("authenticated "+key+" differs")
    return raw
def check(path,reload):
    t=json.loads(pin(path/"merged-table.json","table"))
    m=json.loads(pin(path/"rank-model.json","manifest"))
    raw=pin(path/"rank-model.txt","model")
    fit=json.loads(pin(path/"user-fit.terminal.json","fit"))
    saved=json.loads(fit["stdout"])
    assert fit["exit_code"]==0 and fit["termination"] is None and fit["stderr"]==""
    assert m==saved["manifest"] and m["source_table_sha256"]==P["table"] and m["model_sha256"]==P["model"]
    assert m["model_bytes"]==len(raw) and m["objective"]=="lambdarank" and m["columns"]==t["columns"]
    assert reload["exit_code"]==0 and reload["termination"] is None and reload["stderr"]=="" and 0<reload["fuel_used"]<=100_000_000
    result=json.loads(reload["stdout"])
    assert set(result)=={"model_sha256","metrics"} and result["model_sha256"]==P["model"]
    assert result["metrics"]==saved["metrics"]
    values=expected()["merged"]
    for query,q in zip(t["holdout"],result["metrics"]["queries"],strict=True):
        scores=[stump(raw.decode("ascii"),v["features"][0]) for v in query["rows"]]
        rank=sorted(range(len(scores)),key=lambda i:(-scores[i],i))
        assert q["scores"]==scores and q["rank"]==[query["rows"][i]["doc"] for i in rank]
    assert [q["ndcg"] for q in result["metrics"]["queries"]]==values["ndcg_heldout"]
    return result
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("inputs",type=Path)
    parser.add_argument("reload_terminal",type=Path)
    args=parser.parse_args()
    print(json.dumps(check(args.inputs,json.loads(args.reload_terminal.read_bytes())),sort_keys=True))
