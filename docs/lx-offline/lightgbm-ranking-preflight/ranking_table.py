"""Scoped LX LambdaRank workflows for data-only, explicitly held-out queries."""
import hashlib,json,math,re

SPEC="lx-lightgbm-lambdarank-table-v1"
MODEL="lx-lightgbm-lambdarank-model-v1"
MAX_TABLE=192*1024
MAX_MODEL=8192  # portable text through the bounded workspace path
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")
def require(ok,why):
    if not ok:
        raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(o):return (json.dumps(o,allow_nan=False,ensure_ascii=True,sort_keys=True,separators=(",",":"))+"\n").encode("ascii")
def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,"duplicate JSON key")
        d[k]=v
    return d
def decode(b,cap):
    require(type(b) is bytes and 0<len(b)<=cap,"invalid input size")
    def nonfinite(_):raise ValueError("nonfinite JSON number")
    try:
        return json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=nonfinite)
    except (UnicodeError,RecursionError):
        raise ValueError("invalid UTF-8 or excessive JSON depth") from None
def shape(obj, names):
    require(type(obj) is dict and set(obj)==set(names.split()),"unexpected schema")
def ident(value):
    require(type(value) is str and ID.fullmatch(value),"invalid identifier")
    return value
def numeric(x):
    require(type(x) in (int,float) and -1e100<=x<=1e100,"feature must be finite bounded numeric")
    return float(x)
def blocks(qs, cols, ids, docs, training):
    require(type(qs) is list and (2 if training else 1)<=len(qs)<=64,"invalid query count")
    sizes=[];x=[];y=[];orders=[];informative=0
    for q in qs:
        shape(q,"id rows")
        i=ident(q["id"])
        require(i not in ids,"query overlap or duplicate")
        ids.add(i)
        rows=q["rows"]
        require(type(rows) is list and 2<=len(rows)<=64,"invalid query row count")
        sizes.append(len(rows));levels=set();local=set();ordered=[]
        for row in rows:
            shape(row,"doc features grade")
            doc=ident(row["doc"])
            require(doc not in local and (training or doc not in docs),"document overlap or duplicate")
            local.add(doc)
            f=row["features"];g=row["grade"]
            require(type(f) is list and len(f)==cols,"feature schema drift")
            require(type(g) is int and 0<=g<=3,"grade must be ordinal natively supported")
            x.append([numeric(v) for v in f]);y.append(g);levels.add(g);ordered.append(doc)
            require(len(x)<=(1024 if training else 128),"too many rows")
        if training:docs.update(local)
        informative+=len(levels)>1
        orders.append((i,ordered))
    if training:require(informative>0,"no training query has relevance contrast")
    return x,y,sizes,orders
def work(b):
    q=decode(b,MAX_TABLE)
    shape(q,"schema columns train holdout")
    require(q["schema"]==SPEC,"unknown schema")
    cols=q["columns"]
    require(type(cols) is list and 1<=len(cols)<=32,"invalid feature count")
    columns=list(map(ident,cols));require(len(set(columns))==len(columns),"duplicate feature")
    seen=set(); docs=set()
    train=blocks(q["train"],len(cols),seen,docs,True)
    held=blocks(q["holdout"],len(cols),seen,docs,False)
    require(any(held[1]),"holdout has no informative gain")
    return columns,train,held
def strict_rank_text(raw):
    require(type(raw) is bytes and 0<len(raw)<=MAX_MODEL,"model outside portable bound")
    try:text=raw.decode("ascii")
    except UnicodeError:raise ValueError("model is not ASCII") from None
    head=text.split("\nTree=0\n",1)[0]
    objectives=[line for line in head.splitlines() if line.startswith("objective=")]
    require(text.startswith("tree\nversion=v4\n") and objectives==["objective=lambdarank"],"unexpected model objective")
    return text
def dcg(grades,k):
    return math.fsum(((1<<grade)-1)/math.log2(i+2) for i,grade in enumerate(grades[:k]))
def evaluated(held, scores, leaves, k=4):
    x,y,sizes,orders=held
    require(len(scores)==len(leaves)==len(x),"prediction length mismatch")
    require(all(type(s) is float and math.isfinite(s) for s in scores),"invalid score")
    require(all(type(ls) is list and len(ls)==1 and type(ls[0]) is int and 0<=ls[0]<=1 for ls in leaves),"invalid stump leaf")
    p=0;queries=[]
    for sz,(query,ids) in zip(sizes,orders,strict=True):
        yy=y[p:p+sz]; ss=scores[p:p+sz]; ll=leaves[p:p+sz]; p+=sz
        # Row order is the explicit stable tie breaker, as in the oracle fixture.
        sort=sorted(range(sz),key=lambda i:(-ss[i],i))
        ideal=dcg(sorted(yy,reverse=True),k)
        queries.append(dict(id=query, rank=[ids[i] for i in sort], scores=ss, leaves=ll,
                            ndcg=None if ideal==0 else dcg([yy[i] for i in sort],k)/ideal))
    values=[q["ndcg"] for q in queries if q["ndcg"] is not None]
    require(values,"no defined holdout metric")
    return dict(k=k,queries=queries,mean_ndcg=math.fsum(values)/len(values),undefined_queries=len(queries)-len(values))
def fit(table,backend):
    columns,train,held=work(table)
    X,y,groups,_=train
    m=backend.train(X,y,group=groups,objective="lambdarank",max_depth=1,num_boost_round=1,learning_rate=1.0)
    raw=backend.model_to_string(m).encode("ascii")
    strict_rank_text(raw)
    manifest=wire(dict(schema=MODEL,objective="lambdarank",source_table_sha256=sha(table),
                       columns=columns,model_sha256=sha(raw),model_bytes=len(raw)))
    return raw,manifest,evaluated(held,backend.predict(m,held[0]),backend.predict(m,held[0],pred_leaf=True))
def reload(table,raw,manifest,backend):
    columns,_,held=work(table)
    m=decode(manifest,4096);shape(m,"schema objective source_table_sha256 columns model_sha256 model_bytes")
    expected=dict(schema=MODEL,objective="lambdarank",source_table_sha256=sha(table),columns=columns,
                  model_sha256=sha(raw),model_bytes=len(raw))
    require(type(m["model_bytes"]) is int and m==expected,"model/table provenance mismatch")
    model=backend.model_from_string(strict_rank_text(raw))
    return evaluated(held,backend.predict(model,held[0]),backend.predict(model,held[0],pred_leaf=True))
