"""Offline preflight for the preregistered MIRACL Swahili micro-cohort; no downloader."""
import argparse, collections, gzip, hashlib, json, math, pathlib, re, unicodedata

SEED="lx-miracl-sw-v1"
COLUMNS=["passage_bm25","title_query_coverage","body_bigram_coverage","log1p_body_tokens"]
QUOTAS={"train":8,"validation":4,"heldout":6}
DOC=re.compile(r"([1-9][0-9]*)#([0-9]+)\Z")
def need(ok,msg):
    if not ok: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def key(*arr):return sha("\x00".join((SEED,*arr)).encode("utf-8"))
def wire(x):return (json.dumps(x,allow_nan=False,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii")
def tokens(text):
    s=unicodedata.normalize("NFC",text).casefold(); word=[]; res=[]
    for c in s:
        if unicodedata.category(c)[0] in "LN":word.append(c)
        elif word:res.append("".join(word));word=[]
    if word:res.append("".join(word))
    return res
def topics(path):
    data={}
    for row in path.read_text("utf-8").splitlines():
        part=row.split("\t");need(len(part)==2,"malformed topic");qid,text=part
        need(qid.isascii() and qid.isdecimal() and qid not in data and tokens(text),"malformed/duplicate topic")
        data[qid]=tokens(text)
    return data
def qrels(path, ids):
    d=collections.defaultdict(dict)
    for i,r in enumerate(path.read_text("utf-8").splitlines(),1):
        p=r.split();need(len(p)==4,"malformed qrel row");qid,zero,did,grade=p
        need(qid in ids and zero in ("Q0","0") and DOC.fullmatch(did) and grade in ("0","1"),"invalid qrel")
        need(did not in d[qid],"duplicate judgment")
        d[qid][did]=int(grade)
    need(bool(d),"empty qrels");return d
def corpus(path, wanted):
    got={}
    with gzip.open(path,"rt",encoding="utf-8") as f:
        for line in f:
            item=json.loads(line); did=item.get("docid")
            if did in wanted:
                need(did not in got and type(item.get("title")) is str and type(item.get("text")) is str,"bad corpus row")
                title,body=tokens(item["title"]),tokens(item["text"]);need(body,"selected empty body")
                got[did]=(title,body)
    need(set(got)==set(wanted),"judged passage missing from corpus")
    return got
def select(train,dev,train_labels,dev_labels):
    need(not set(train)&set(dev),"official topic IDs overlap")
    raw=collections.defaultdict(dict)
    for split,ts,jud in (("official_train",train,train_labels),("official_dev",dev,dev_labels)):
        for qid in jud:
            pool="heldout" if split=="official_dev" else ("validation" if int(key("split",qid)[:2],16)%3==0 else "train")
            raw[pool][qid]=(ts[qid],jud[qid])
    copies=collections.defaultdict(set); articles=collections.defaultdict(set)
    for pool, group in raw.items():
        for qid,(text,jud) in group.items():
            copies[tuple(text)].add(pool)
            for did in jud:articles[DOC.fullmatch(did)[1]].add(pool)
    query_bad={q for q,p in copies.items() if len(p)>1}
    article_bad={a for a,p in articles.items() if len(p)>1}
    ids={}; counts={}
    for pool,n in QUOTAS.items():
        eligible={}
        for qid,(text,jud) in raw[pool].items():
            if tuple(text) in query_bad:continue
            ds=[did for did in jud if DOC.fullmatch(did)[1] not in article_bad]
            if len(ds)>=6:eligible[qid]=ds
        counts[pool]=len(eligible);need(counts[pool]>=n,"insufficient eligible queries")
        chosen=sorted(eligible,key=lambda qi:(key("query",pool,qi),qi))[:n]
        ids[pool]={qid:sorted(eligible[qid],key=lambda did:(key("doc",pool,qid,did),did))[:6] for qid in chosen}
    return ids,counts,{"normalized_query_overlap":len(query_bad),"article_overlap":len(article_bad)}
def features(q, title, body, count, avgl, df):
    terms=set(q); body_counts=collections.Counter(body)
    k1,b=1.2,.75; norm=k1*(1-b+b*len(body)/avgl)
    bm=math.fsum(math.log1p((count-df[t]+.5)/(df[t]+.5))*body_counts[t]*(k1+1)/(body_counts[t]+norm)
                 for t in sorted(terms))
    bq=set(zip(q,q[1:])); bd=set(zip(body,body[1:]))
    return [bm,len(terms&set(title))/len(terms),len(bq&bd)/len(bq) if bq else 0.,math.log1p(len(body))]
def ndcg(labels,rank):
    discounts=[1/math.log2(i+2) for i in range(min(4,len(rank)))]
    best=math.fsum(g*w for g,w in zip(sorted(labels,reverse=True),discounts))
    return math.fsum(labels[i]*w for i,w in zip(rank,discounts))/best if best else None
def baseline(groups):
    results=[]
    for q in groups:
        rows=q["rows"]; grades=[r["grade"] for r in rows]; fixed=list(range(len(rows)))
        bm=sorted(fixed,key=lambda i:(-rows[i]["features"][0],i))
        results.append(dict(id=q["id"],bm25_ndcg=ndcg(grades,bm),hash_order_ndcg=ndcg(grades,fixed)))
    return results
def stage(t,d,tj,dj,cfile):
    idx,counts,excluded=select(t,d,tj,dj); qdata={**t,**d}; gs={**tj,**dj}
    with_data=corpus(cfile,{did for qq in idx.values() for docs in qq.values() for did in docs})
    bodies={did:with_data[did][1] for docs in idx["train"].values() for did in docs}
    avg=math.fsum(map(len,bodies.values()))/len(bodies);need(avg>0,"empty train corpus")
    df=collections.Counter(w for body in bodies.values() for w in set(body))
    groups={}; query_ids={}; article_ids={}
    for pool,qs in idx.items():
        groups[pool]=[]
        query_ids[pool]=set(qs);article_ids[pool]=set()
        for q,docs in qs.items():
            rows=[]
            for did in docs:
                article_ids[pool].add(DOC.fullmatch(did)[1])
                rows.append(dict(doc=did.replace("#","-"),features=features(qdata[q],*with_data[did],len(bodies),avg,df),grade=gs[q][did]))
            groups[pool].append(dict(id=q,rows=rows))
    for a in QUOTAS:
        for b in QUOTAS:
            if a!=b:need(not(query_ids[a]&query_ids[b] or article_ids[a]&article_ids[b]),"final pools leaked")
    need(any(len({x["grade"] for x in g["rows"]})>1 for g in groups["train"]),"no train contrast")
    return dict(columns=COLUMNS,groups=groups,eligible_counts=counts,excluded=excluded,train_dedup_passages=len(bodies),train_avg_length=avg,
                baselines={k:baseline(groups[k]) for k in ("validation","heldout")})
if __name__=="__main__":
    p=argparse.ArgumentParser(__doc__)
    for n in ("train_topics","dev_topics","train_qrels","dev_qrels","corpus","output"):p.add_argument(n,type=pathlib.Path)
    a=p.parse_args(); t=topics(a.train_topics);d=topics(a.dev_topics)
    need(sha(a.corpus.read_bytes())=="1a604a6571cd74061ba2778082bfff7eddc734c9076e11c5bad04125a39fd246","official corpus SHA mismatch")
    result=stage(t,d,qrels(a.train_qrels,t),qrels(a.dev_qrels,d),a.corpus)
    with a.output.open("xb") as o:o.write(wire(result))
