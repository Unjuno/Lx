import json, math, sys
from pathlib import Path
import ranking_inference as api
import ranking_table as t
from check_model_rank import stump
from oracle_rank import expected

P=Path(sys.argv[1]); raw=(P/"rank-model.txt").read_bytes(); man=(P/"rank-model.json").read_bytes()
table=(P/"unlabeled.json").read_bytes(); root=t.sha(man)
class ParsedReadOnly:
    calls=0
    def model_from_string(self,text):self.calls+=1;return text
    def predict(self,model,rows):return [stump(model,row[0]) for row in rows]
    def train(self,*_,**__):raise AssertionError("training is forbidden")
def check(result):
    assert result["inference_table_sha256"]==t.sha(table)
    assert result["training_table_sha256"]==json.loads(man)["source_table_sha256"]
    assert result["manifest_sha256"]==root and result["model_sha256"]==t.sha(raw)
    ordered=[["newB","newC","newA","newD"],["newG","newE","newF"]]
    expected_scores=expected()["merged"]["scores"]
    for i,(q,rank) in enumerate(zip(result["queries"],ordered,strict=True)):
        assert q["id"]==f"unseen{i}" and q["rank"]==rank
        assert all(math.isclose(x,expected_scores[j],rel_tol=0,abs_tol=5e-4)
                   for x,j in zip(q["scores"],([0,0,1,1] if i==0 else [0,1,1]),strict=True))
    return result
if __name__=="__main__":
    evidence=check(api.predict(table,raw,man,root,ParsedReadOnly()))
    cases=[(table,raw+b"\n",man,root),(table,raw,man+b"\n",root),
           (table,raw,man,"0"*64)]
    for mut in (
      lambda d:d.update(columns=["swap"]),
      lambda d:d["queries"][0]["rows"][0].update(grade=2),
      lambda d:d["queries"][0]["rows"][0].update(features=[True]),
      lambda d:d["queries"][0]["rows"][0].update(features=[0,1]),
      lambda d:d["queries"][0]["rows"][1].update(doc="newA"),
      lambda d:d["queries"][1].update(id="unseen0"),
    ):
        obj=json.loads(table); mut(obj);cases.append((t.wire(obj),raw,man,root))
    for val in cases:
        b=ParsedReadOnly()
        try:api.predict(*val,b)
        except ValueError:assert b.calls==0
        else:raise AssertionError("accepted invalid inference")
    print(json.dumps(dict(host_only=True,rejected_before_deserialization=len(cases),result=evidence),sort_keys=True))
