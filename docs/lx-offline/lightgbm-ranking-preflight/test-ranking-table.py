import ast,json,math,pathlib,sys
import ranking_table as api
from oracle_rank import ROWS,PROFILES,HELD,expected
from check_model_rank import stump

def fixture(sizes):
    idx=0; train=[]
    def row(prefix,i,x,y):return dict(doc=f"{prefix}{i}",features=[x],grade=y)
    for j,n in enumerate(sizes):
        train.append(dict(id=f"train{j}",rows=[row("tr",i,*ROWS[i]) for i in range(idx,idx+n)]));idx+=n
    held=[dict(id=f"held{j}",rows=[row(f"te{j}_",i,*xy) for i,xy in enumerate(q)]) for j,q in enumerate(HELD)]
    return dict(schema=api.SPEC, columns=["x"], train=train, holdout=held)
def bad(mut):
    q=fixture(PROFILES["pairs"]);mut(q)
    try:api.work(api.wire(q))
    except ValueError:return
    raise AssertionError("accepted malformed table")
def main():
    d=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2])
    for key,sizes in PROFILES.items():
        q=fixture(sizes); encoded=api.wire(q); out.joinpath(key+"-table.json").write_bytes(encoded)
        columns,train,held=api.work(encoded)
        assert columns==["x"] and train[2]==sizes
        for x,y in zip(train[0],train[1],strict=True):assert (int(x[0]),y) in ROWS
        real=d.joinpath(key+".txt").read_bytes()
        want=expected()[key]; xs=[int(r[0]) for r in held[0]]; model=api.strict_rank_text(real)
        scores=[stump(model,x) for x in xs]
        for x,s in zip(xs,scores,strict=True): assert math.isclose(s,want["scores"][x],abs_tol=5e-4)
        result=api.evaluated(held,scores,[[x] for x in xs])
        assert [r["ndcg"] for r in result["queries"]]==want["ndcg_heldout"]
        class ReadOnlyBackend:
            def train(self,*args,**kw):raise AssertionError("reload must not fit")
            def model_from_string(self,t):assert t==model;return t
            def predict(self,t,X,pred_leaf=False):
                assert t==model
                return [[int(row[0])] for row in X] if pred_leaf else [stump(t,row[0]) for row in X]
        pin=api.wire(dict(schema=api.MODEL,objective="lambdarank",source_table_sha256=api.sha(encoded),columns=columns,model_sha256=api.sha(real),model_bytes=len(real)))
        assert api.reload(encoded,real,pin,ReadOnlyBackend())==result
        for wrong in [real+b"\n",real.replace(b"lambdarank",b"regression")]:
            try:api.reload(encoded,wrong,pin,ReadOnlyBackend())
            except ValueError:pass
            else:raise AssertionError("wrong model accepted")
        try:api.reload(encoded+b" ",real,pin,ReadOnlyBackend())
        except ValueError:pass
        else:raise AssertionError("wrong input provenance accepted")
    for change in [
        lambda q:q["holdout"][0].update(id=q["train"][0]["id"]),
        lambda q:q["holdout"][0]["rows"][0].update(doc=q["train"][0]["rows"][0]["doc"]),
        lambda q:q["holdout"][0]["rows"][1].update(doc=q["holdout"][0]["rows"][0]["doc"]),
        lambda q:q["holdout"][0]["rows"][0].update(features=[0,1]),
        lambda q:q["train"][0]["rows"][0].update(features=[True]),
        lambda q:q["train"][0]["rows"][0].update(grade=4),
        lambda q:q["train"][0]["rows"].pop(),
        lambda q:q.update(columns=["x","x"]),
        lambda q:q.update(holdout=[]),
    ]:bad(change)
    for data in (b'{"schema":"ok","schema":"bad"}',b'{"x":NaN}',b'{"x":Infinity}'):
        try:api.work(data)
        except ValueError:pass
        else:raise AssertionError("malformed JSON accepted")
    print(json.dumps(dict(host_only=True,no_guest=True,real_saved_models=2,reload_provenance_negative_cases=6,malformed_tables=12)))
if __name__=="__main__":main()
