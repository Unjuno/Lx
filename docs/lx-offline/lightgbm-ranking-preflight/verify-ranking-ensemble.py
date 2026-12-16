"""Host-only final receipt verifier. Does not fit or start guests."""
import base64,hashlib,json,math,pathlib,sys,zlib
from ranking_ensemble_oracle import parse,score
from ranking_ensemble_fixture import fit_table
import ranking_table as t
raw=pathlib.Path(sys.argv[1]).read_bytes(); term=json.loads(raw)
assert term["exit_code"]==0 and term["termination"] is None and term["stderr"]=="" and 0<term["fuel_used"]<=160_000_000
payload=json.loads(term["stdout"]); fixture=fit_table()
assert payload["table_sha256"]==t.sha(fixture)=="8f05c21e8a05ebf696d5a9b000f024defd32b27835cea21ca68e1795d72b8d97"
assert set(payload["results"])=={"1","4"}
held=t.work(fixture)[2]; means={};model_pins={}
for r in ("1","4"):
    o=payload["results"][r]; z=zlib.decompressobj()
    model=z.decompress(base64.b64decode(o["model"],validate=True),8193)
    assert z.eof and not z.unused_data and not z.unconsumed_tail and len(model)<=8192
    model_pins[r]=t.sha(model); assert model_pins[r]==o["model_sha256"]
    parsed=parse(model); assert o["tree_count"]==len(parsed[1])==int(r) and all(len(q[-1])==2 for q in parsed[1])
    scores,leaves=score(parsed,held[0]); i=0; ndcg=[]
    for n,(qid,docs),actual in zip(held[2],held[3],o["metrics"]["queries"],strict=True):
        assert qid==actual["id"] and len(actual["scores"])==n and actual["leaves"]==leaves[i:i+n]
        assert all(abs(a-b)<=5e-13 for a,b in zip(scores[i:i+n],actual["scores"],strict=True))
        order=sorted(range(n),key=lambda k:(-actual["scores"][k],k))
        exact=sorted(range(n),key=lambda k:(-scores[i+k],k))
        assert order==exact and actual["rank"]==[docs[k] for k in exact]
        gg=held[1][i:i+n]
        discounts=[1/math.log2(j+2) for j in range(min(4,n))]
        base=sum((2**g-1)*w for g,w in zip(sorted(gg,reverse=True),discounts))
        measure=sum((2**gg[k]-1)*w for k,w in zip(exact,discounts))/base
        assert math.isclose(measure,actual["ndcg"],abs_tol=3e-16,rel_tol=0)
        ndcg.append(measure);i+=n
    means[r]=sum(ndcg)/len(ndcg);assert math.isclose(means[r],o["metrics"]["mean_ndcg"],abs_tol=3e-16,rel_tol=0)
    assert i==len(held[0])
assert model_pins["1"]!=model_pins["4"]
print(json.dumps(dict(model_sha256=model_pins,ndcg=means,delta=means["4"]-means["1"],exact_sum_tolerance=5e-13,original_terminal_sha256=hashlib.sha256(raw).hexdigest()),sort_keys=True))
