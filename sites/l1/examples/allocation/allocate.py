import hashlib
import json
import os
import re

def need(ok,message):
    if not ok:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def read_named(name,limit=4096):
    with open('/work/input-'+name+'.bin','rb') as f:
        value=f.read(limit+1)
    need(0<len(value)<=limit,'named input size')
    return value

def csv_rows(raw,head):
    text=raw.decode('ascii')
    need(text.endswith('\n') and '\r' not in text,'expected canonical ASCII CSV')
    rows=[line.split(',') for line in text[:-1].split('\n')]
    need(rows[0]==head and all(len(row)==len(head) for row in rows),'unexpected CSV schema')
    return rows[1:]

def ident(name):
    return re.fullmatch('[a-z][a-z0-9_]{0,11}',name) is not None

def uint(value,cap):
    need(re.fullmatch('0|[1-9][0-9]{0,3}',value) is not None,'invalid integer')
    n=int(value)
    need(n<=cap,'integer bound')
    return n

def model(raw_cap,raw_jobs):
    cap_rows=csv_rows(raw_cap,['pool','capacity'])
    pools=[p for p,_ in cap_rows]
    need(2<=len(pools)<=8 and len(set(pools))==len(pools) and all(map(ident,pools)),'pool ids')
    cap=[uint(v,32) for _,v in cap_rows]
    need(all(cap) and sum(cap)<=128,'capacity bound')
    job_rows=csv_rows(raw_jobs,['job','demand',*pools])
    jobs=[r[0] for r in job_rows]
    need(2<=len(jobs)<=16 and len(set(jobs))==len(jobs) and all(map(ident,jobs)),'job ids')
    demands=[uint(r[1],32) for r in job_rows]
    need(all(demands) and sum(demands)<=min(128,sum(cap)),'demand bound')
    costs=[[None if v=='-' else uint(v,99) for v in r[2:]] for r in job_rows]
    need(all(any(v is not None for v in row) for row in costs),'ineligible job')
    need(not set(pools)&set(jobs) and not {'source','sink'}&set(pools+jobs),'reserved or conflicting name')
    return pools,cap,jobs,demands,costs

def arcs(M):
    pools,cap,jobs,demand,costs=M
    m,n=len(jobs),len(pools)
    sink=m+n+1
    return sink+1, (
      [(0,1+i,d,0,(-1,i)) for i,d in enumerate(demand)]
      +[(1+i,m+1+j,demand[i],c,(i,j)) for i,row in enumerate(costs)
        for j,c in enumerate(row) if c is not None]
      +[(m+1+j,sink,c,0,(j,-1)) for j,c in enumerate(cap)]
    )

def canonical_plan(M,X):
    pools,cap,jobs,demand,costs=M
    lines=['job,pool,units,unit_cost']
    for i,row in enumerate(X):
        for j,k in enumerate(row):
            if k: lines.append(f'{jobs[i]},{pools[j]},{k},{costs[i][j]}')
    return ('\n'.join(lines)+'\n').encode('ascii')

def exact_json(x):
    return (json.dumps(x,allow_nan=False,sort_keys=True,separators=(',',':'))+'\n').encode('ascii')

def optimize(M):
    pools,cap,jobs,demand,costs=M
    N,edges=arcs(M); graph=[[] for _ in range(N)]
    def edge(u,v,c,w):
        e=[v,len(graph[v]),c,w]
        graph[u].append(e);graph[v].append([u,len(graph[u])-1,0,-w])
        return e
    direct={key:edge(u,v,k,c) for u,v,k,c,key in edges}
    flow=0;needed=sum(demand);steps=0
    while flow<needed:
        dist=[10**8]*N;prior=[None]*N;dist[0]=0
        for _ in range(N-1):
            changed=False
            for u,group in enumerate(graph):
                if dist[u]==10**8: continue
                for k,(v,rev,left,w) in enumerate(group):
                    if left and dist[v]>dist[u]+w:
                        dist[v]=dist[u]+w;prior[v]=(u,k);changed=True
            if not changed: break
        need(prior[-1] is not None,'no feasible complete allocation')
        q=needed-flow;v=N-1;path=[]
        while v:
            need(len(path)<N and prior[v] is not None,'invalid shortest path')
            u,k=prior[v];e=graph[u][k];q=min(q,e[2]);path.append((u,k));v=u
        need(q>0,'zero augmentation')
        for u,k in path:
            e=graph[u][k];e[2]-=q;graph[e[0]][e[1]][2]+=q
        flow+=q;steps+=1
    potential=[0]*N
    for _ in range(N):
        changed=False
        for u,row in enumerate(graph):
            for v,rev,left,w in row:
                if left and potential[v]>potential[u]+w:
                    potential[v]=potential[u]+w;changed=True
        if not changed: break
    else: raise ValueError('negative residual cycle')
    X=[[demand[i]-direct[i,j][2] if (i,j) in direct else 0 for j in range(len(pools))]
       for i in range(len(jobs))]
    cost=sum(k*costs[i][j] for i,row in enumerate(X) for j,k in enumerate(row) if k)
    return X,potential,cost,steps

def produce(raw_cap,raw_jobs):
    M=model(raw_cap,raw_jobs)
    X,p,cost,steps=optimize(M)
    plan=canonical_plan(M,X)
    cert=exact_json(dict(schema='lx.transport.proof/v1',capacity_sha256=sha(raw_cap),
       jobs_sha256=sha(raw_jobs),plan_sha256=sha(plan),nodes=['source',*M[2],*M[0],'sink'],
       potential=p,units=sum(M[3]),cost=cost,augmentations=steps))
    return plan,cert

def main():
    a,b=read_named('capacity'),read_named('jobs')
    plan,cert=produce(a,b)
    outputs=json.loads(os.environ['L1_OUTPUT_FDS'])
    need(set(outputs)=={'plan','certificate'},'expected two named sinks')
    for name,value in [('plan',plan),('certificate',cert)]:
        need(len(value)<=4096 and os.write(outputs[name],value)==len(value),'output write')
    print(exact_json(dict(plan_sha256=sha(plan),certificate_sha256=sha(cert))).decode().strip())

if __name__=='__main__':
    main()
