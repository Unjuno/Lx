"""Pinned synthetic tied-score and missing-value stress cases for LambdaRank."""
import copy
import math
import ranking_table as t
from oracle_rank import ROWS

def table():
    def row(doc,x,y,c=3):
        return dict(doc=doc,features=[x,c],grade=y)
    train=[dict(id=f"tr{j}",rows=[row(f"train{i}",*ROWS[i]) for i in range(j*4,(j+1)*4)]) for j in range(6)]
    held=[
        dict(id="ties",rows=[row("r2",0,1),row("r1",0,3),row("r4",1,2),row("r3",1,0)]),
        dict(id="zero-gain",rows=[row("z2",1,0),row("z1",0,0),row("z3",0,0)]),
    ]
    return dict(schema=t.SPEC,columns=["x","constant"],train=train,holdout=held)
def variants():
    base=table()
    for split in ("train","holdout"):
        for index in (0,1):
            case=copy.deepcopy(base)
            case[split][0]["rows"][0]["features"][index]=None
            yield (f"{split}-null-col{index}",t.wire(case))
    yield "nan",t.wire(base).replace(b'[1,3]',b'[NaN,3]',1)
    yield "infinite",t.wire(base).replace(b'[1,3]',b'[1,1e999]',1)
def check(result):
    assert result["k"]==4 and result["undefined_queries"]==1
    scores=[0.7590166929111872,-0.7073317982329927]
    # Direct gains/discounts, independent of ranking_table.dcg.
    dcg=1+7/math.log2(3)+3/2
    ideal=7+3/math.log2(3)+1/2
    val=dcg/ideal
    ties,zero=result["queries"]
    assert ties["id"]=="ties" and ties["rank"]==["r2","r1","r4","r3"]
    assert zero["id"]=="zero-gain" and zero["rank"]==["z1","z3","z2"]
    for got,want in zip(ties["scores"],[scores[0],scores[0],scores[1],scores[1]],strict=True):
        assert math.isclose(got,want,abs_tol=5e-4,rel_tol=0)
    for got,want in zip(zero["scores"],[scores[1],scores[0],scores[0]],strict=True):
        assert math.isclose(got,want,abs_tol=5e-4,rel_tol=0)
    assert ties["scores"][0]==ties["scores"][1] and ties["scores"][2]==ties["scores"][3]
    assert zero["scores"][1]==zero["scores"][2]
    assert ties["leaves"]==[[0],[0],[1],[1]] and zero["leaves"]==[[1],[0],[0]]
    assert math.isclose(ties["ndcg"],val,abs_tol=3e-16) and zero["ndcg"] is None
    assert result["mean_ndcg"]==ties["ndcg"]
def check_missing(fit):
    for label,data in variants():
        try:fit(data)
        except ValueError:continue
        raise AssertionError("unexpectedly admitted "+label)
    return 6
