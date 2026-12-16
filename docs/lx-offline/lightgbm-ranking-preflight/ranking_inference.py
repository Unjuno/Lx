"""Load an authenticated LX LambdaRank model, then rank new unlabeled queries."""
import math
import ranking_table as t

SPEC="lx-lightgbm-lambdarank-inference-v1"
def query_table(raw,columns):
    obj=t.decode(raw,128*1024)
    t.shape(obj,"schema columns queries")
    t.require(obj["schema"]==SPEC and obj["columns"]==columns,"inference feature schema mismatch")
    groups=obj["queries"]
    t.require(type(groups) is list and 1<=len(groups)<=64,"invalid inference query count")
    seen=set(); matrix=[]; identity=[]
    for q in groups:
        t.shape(q,"id rows")
        ident=t.ident(q["id"])
        t.require(ident not in seen,"duplicate query")
        seen.add(ident)
        rows=q["rows"]
        t.require(type(rows) is list and 2<=len(rows)<=64,"invalid query row count")
        docs=[]
        for r in rows:
            t.shape(r,"doc features")
            d=t.ident(r["doc"])
            v=r["features"]
            t.require(d not in docs and type(v) is list and len(v)==len(columns),"duplicate document or invalid features")
            docs.append(d);matrix.append([t.numeric(x) for x in v])
            t.require(len(matrix)<=128,"too many inference rows")
        identity.append((ident,docs))
    return matrix,identity

def predict(queries,model,manifest,expected_manifest_sha256,backend):
    # The manifest digest must come from a retained trusted fit/checkpoint, never from the query table.
    t.require(type(expected_manifest_sha256) is str and t.sha(manifest)==expected_manifest_sha256,"untrusted model manifest")
    m=t.decode(manifest,4096)
    t.shape(m,"schema objective source_table_sha256 columns model_sha256 model_bytes")
    t.require(m["schema"]==t.MODEL and m["objective"]=="lambdarank","wrong manifest model")
    t.require(type(m["model_bytes"]) is int and m["model_bytes"]==len(model) and t.sha(model)==m["model_sha256"],"saved model differs")
    t.require(type(m["source_table_sha256"]) is str and len(m["source_table_sha256"])==64 and
              all(c in "0123456789abcdef" for c in m["source_table_sha256"]),"invalid training provenance")
    columns=m["columns"]
    t.require(type(columns) is list and 1<=len(columns)<=32,"invalid manifest features")
    columns=list(map(t.ident,columns)); t.require(len(set(columns))==len(columns),"duplicate manifest feature")
    table,identity=query_table(queries,columns)
    t.require(t.sha(queries)!=m["source_table_sha256"],"not an independent inference table")
    model_obj=backend.model_from_string(t.strict_rank_text(model))
    scores=backend.predict(model_obj,table)
    t.require(type(scores) is list and len(scores)==len(table) and
              all(type(v) is float and math.isfinite(v) for v in scores),"invalid prediction")
    results=[]; start=0
    for q,docs in identity:
        nx=start+len(docs); indices=sorted(range(start,nx),key=lambda j:(-scores[j],j))
        results.append(dict(id=q,rank=[docs[i-start] for i in indices],
                            scores=[scores[i] for i in indices])); start=nx
    return dict(inference_table_sha256=t.sha(queries),training_table_sha256=m["source_table_sha256"],
                model_sha256=m["model_sha256"],manifest_sha256=expected_manifest_sha256,queries=results)
