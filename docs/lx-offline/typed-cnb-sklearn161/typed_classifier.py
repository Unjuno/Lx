"""Data-only classifier fit, independent label join/scoring, and result recovery."""
import hashlib,json,math,re

def unique(items):
    d={}
    for k,v in items:
        if k in d: raise ValueError("duplicate key")
        d[k]=v
    return d
def reject(_): raise ValueError("nonfinite JSON")
def parse(raw,cap):
    if len(raw)>cap: raise ValueError("document too large")
    return json.loads(raw,object_pairs_hook=unique,parse_constant=reject)
def require(x):
    if not x: raise ValueError("invalid typed classification data")
def number(x,bound):
    return type(x) in (int,float) and 0<=x<=bound and math.isfinite(x)
def label(x):
    return type(x) is int and -100000<=x<=100000
def ident(x):
    return isinstance(x,str) and re.fullmatch("[a-z0-9][a-z0-9_-]{0,31}",x) is not None
def sequence(x,n,m):
    return isinstance(x,list) and n<=len(x)<=m
def field(x,keys):
    return isinstance(x,dict) and set(x)==set(keys)
def canonical(d):
    return json.dumps(d,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def decode(raw):
    d=parse(raw,65536)
    require(field(d,("schema","train","y","weight","alpha","queries","truth","positive")))
    require(d["schema"]=="lx-classify/1")
    return d

def fit_predict(cls,d):
    import numpy as np
    from scipy.sparse import csr_matrix
    rows,y,w,alpha,q=(d[k] for k in ("train","y","weight","alpha","queries"))
    require(sequence(rows,3,128) and sequence(alpha,1,32) and all(number(a,1e3) and a>0 for a in alpha))
    n=len(rows);p=len(alpha)
    def valid_row(r): return sequence(r,p,p) and all(number(t,1e4) for t in r)
    require(all(valid_row(r) for r in rows))
    require(sequence(y,n,n) and all(label(v) for v in y) and 2<=len(set(y))<=8)
    require(sequence(w,n,n) and all(number(v,1e4) for v in w))
    require(set(y)=={k for k,v in zip(y,w,strict=True) if v>0})
    require(sequence(q,2,64) and all(field(r,("id","x")) and ident(r["id"]) and valid_row(r["x"]) for r in q))
    require(len({r["id"] for r in q})==len(q))
    convert=lambda a:csr_matrix(np.asarray(a,dtype=float))
    m=cls(alpha=np.asarray(alpha,dtype=float),norm=False).fit(convert(rows),y,sample_weight=np.asarray(w,float))
    z=convert([r["x"] for r in q])
    pred=m.predict(z).tolist()
    probs=m.predict_proba(z).tolist()
    out=dict(schema="lx-probabilities/1",classes=m.classes_.tolist(),
             rows=[dict(id=r["id"],prediction=k,prob=v) for r,k,v in zip(q,pred,probs,strict=True)])
    raw=canonical(out)
    return raw,digest(raw)

def recover(raw,sha):
    require(len(raw)<=65536 and isinstance(sha,str) and digest(raw)==sha)
    d=parse(raw,65536)
    require(field(d,("schema","classes","rows")) and d["schema"]=="lx-probabilities/1")
    classes=d["classes"]
    require(sequence(classes,2,8) and all(label(c) for c in classes) and classes==sorted(set(classes)))
    rows=d["rows"]
    require(sequence(rows,2,64))
    for r in rows:
        require(field(r,("id","prob","prediction")) and ident(r["id"]) and label(r["prediction"]) and r["prediction"] in classes)
        p=r["prob"]
        require(sequence(p,len(classes),len(classes)) and all(number(t,1.0) for t in p) and abs(sum(p)-1)<=1e-9)
        require(classes[p.index(max(p))]==r["prediction"])
    require(len({r["id"] for r in rows})==len(rows) and canonical(d)==raw)
    return d

def score(ap,auc,artifact,truth,positive):
    c=artifact["classes"]; rows=artifact["rows"]; ids=[r["id"] for r in rows]
    require(label(positive) and positive in c and sequence(truth,len(ids),len(ids)))
    require(all(field(t,("id","y")) and ident(t["id"]) and label(t["y"]) and t["y"] in c for t in truth))
    y={r["id"]:r["y"] for r in truth}
    require(set(y)==set(ids))
    target=[int(y[k]==positive) for k in ids]
    require(len(set(target))==2)
    values=[r["prob"][c.index(positive)] for r in rows]
    return dict(ap=float(ap(target,values)),auc=float(auc(target,values)),positive=positive)
