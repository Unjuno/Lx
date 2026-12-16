"""No official data or WASI needed; use synthetic private bytes only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,json,math
import prepare_miracl as m

with TemporaryDirectory() as tmp:
    p=Path(tmp)
    t={str(i):m.tokens(f"word query {i}") for i in range(1,100)}
    d={str(i):m.tokens(f"word query {i}") for i in range(101,125)}
    labels={q:{f"{int(q)*100+j}#0":j%2 for j in range(10)} for q in t|d}
    labels["1"]["999999#0"]=0; labels["101"]["999999#1"]=1
    t["1"]=d["101"]=["overlap"]
    tj={q:labels[q] for q in t};dj={q:labels[q] for q in d}
    f=p/"synthetic.jsonl.gz"
    with gzip.open(f,"wt",encoding="utf-8") as out:
        for q,docs in labels.items():
            for j,did in enumerate(docs):
                out.write(json.dumps(dict(docid=did,title="word",text=f"word query {q}" if j%2 else "other word"))+"\n")
    a=m.stage(t,d,tj,dj,f); b=m.stage(t,d,tj,dj,f)
    assert m.wire(a)==m.wire(b) and a["excluded"]=={"article_overlap":1,"normalized_query_overlap":1}
    assert [len(a["groups"][x]) for x in ("train","validation","heldout")]==[8,4,6]
    assert all(len(group["rows"])==6 for q in a["groups"].values() for group in q)
    rev=lambda x:{q:{d:1-g for d,g in docs.items()} for q,docs in x.items()}
    assert m.select(t,d,tj,dj)==m.select(t,d,rev(tj),rev(dj))
    vals=m.features(["one"],["one"],["one"],1,1,{"one":1})
    assert abs(vals[0]-math.log1p(1/3))<1e-15 and vals[1:]==[1.0,0.,math.log(2)]
    assert m.ndcg([0,1],[0,1])==1/math.log2(3) and m.ndcg([0,0],[1,0]) is None
    assert m.tokens("A\u0301-b ß 2")==["á","b","ss","2"]
print("MIRACL synthetic host-only checks passed")
