"""Independent read-only evaluator of bounded numeric LightGBM v4 LambdaRank text."""
import math,re

def require(ok,reason):
    if not ok:raise ValueError(reason)
def kv(text):
    d={}
    for l in text.splitlines():
        k,sep,v=l.partition("=")
        require(sep and k and k not in d,"malformed duplicate field")
        d[k]=v
    return d
def numbers(d,key,n,cast,check=lambda x:True):
    require(key in d,"missing field")
    a=[cast(x) for x in d[key].split()]
    require(len(a)==n and all(check(x) for x in a),"bad field values: "+key)
    return a
def i(v):
    require(re.fullmatch(r"-?(?:0|[1-9][0-9]*)",v) is not None,"invalid integer")
    return int(v)
def parse(raw):
    require(type(raw) is bytes and 0<len(raw)<=8192,"invalid model size")
    require(all(c==10 or 32<=c<=126 for c in raw),"invalid characters")
    s=raw.decode("ascii")
    header,sep,tail=s.partition("\n\n")
    require(sep and header.startswith("tree\n"),"invalid tree header")
    h=kv(header.removeprefix("tree\n"))
    require((h.get("version"),h.get("num_class"),h.get("num_tree_per_iteration"),h.get("objective"))==
            ("v4","1","1","lambdarank"),"not native bounded ranking model")
    features=i(h["max_feature_idx"])+1
    require(1<=features<=32,"invalid dimensions")
    require(h.get("feature_names")== " ".join(f"Column_{j}" for j in range(features)),"feature order differs")
    sizes=[i(k) for k in h["tree_sizes"].split()]
    require(1<=len(sizes)<=8 and all(n>0 for n in sizes),"invalid tree sizes")
    out=[]
    for ti,n in enumerate(sizes):
        block,tail=tail[:n],tail[n:]
        require(len(block)==n and block.endswith("\n\n\n"),"invalid tree framing")
        by=kv(block[:-3]); require(by.get("Tree")==str(ti) and by.get("num_cat")=="0" and by.get("is_linear")=="0","unsupported tree")
        nl=i(by["num_leaves"]); require(1<=nl<=8,"invalid leaf count"); m=nl-1
        f=numbers(by,"split_feature",m,i,lambda x:0<=x<features)
        threshold=numbers(by,"threshold",m,float,math.isfinite)
        numbers(by,"decision_type",m,i,lambda x:x in (0,2))
        l=numbers(by,"left_child",m,i,lambda x:-nl<=x<m)
        r=numbers(by,"right_child",m,i,lambda x:-nl<=x<m)
        value=numbers(by,"leaf_value",nl,float,math.isfinite)
        seen=set()
        def visit(k,depth=0):
            require(k not in seen and depth<=3,"cyclic or over-deep tree")
            seen.add(k)
            if k>=0:
                require(depth<3,"over-deep internal split");visit(l[k],depth+1);visit(r[k],depth+1)
        visit(0 if m else -1)
        require(len(seen)==2*nl-1,"unreachable nodes")
        out.append((f,threshold,l,r,value))
    require(tail=="end of trees\n","trailing model bytes differ")
    return features,out

def score(model, rows):
    columns,trees=model; sums=[]; leaves=[]
    for row in rows:
        require(len(row)==columns and all(math.isfinite(x) for x in row),"invalid model input")
        leafpath=[]; contributions=[]
        for f,threshold,left,right,weights in trees:
            node=0 if f else -1
            while node>=0:node=left[node] if row[f[node]]<=threshold[node] else right[node]
            leafpath.append(-node-1);contributions.append(weights[-node-1])
        sums.append(math.fsum(contributions));leaves.append(leafpath)
    return sums,leaves
