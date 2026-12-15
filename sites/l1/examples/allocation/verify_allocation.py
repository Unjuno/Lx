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

def verify(cap_raw,jobs_raw,plan,cert_raw):
    M=model(cap_raw,jobs_raw)
    pools,cap,jobs,demand,costs=M
    N,edges=arcs(M)
    cert=json.loads(cert_raw)
    need(cert_raw==exact_json(cert),'noncanonical or duplicate-key certificate')
    need(set(cert)=={'schema','capacity_sha256','jobs_sha256','plan_sha256',
                     'nodes','potential','units','cost','augmentations'},'certificate schema')
    need(cert['schema']=='lx.transport.proof/v1' and
         cert['capacity_sha256']==sha(cap_raw) and cert['jobs_sha256']==sha(jobs_raw)
         and cert['plan_sha256']==sha(plan),'certificate identity')
    need(cert['nodes']==['source',*jobs,*pools,'sink'],'certificate node order')
    p=cert['potential']
    need(type(p) is list and len(p)==N and all(type(a) is int and -16384<=a<=16384 for a in p),'dual bound')
    need(type(cert['augmentations']) is int and 1<=cert['augmentations']<=sum(demand),'augmentation count')
    X=[[0]*len(pools) for _ in jobs]
    for j,r,q,c in csv_rows(plan,['job','pool','units','unit_cost']):
        need(j in jobs and r in pools,'unknown plan key')
        i,k=jobs.index(j),pools.index(r)
        units=uint(q,32)
        need(units>0 and not X[i][k] and costs[i][k] is not None and uint(c,99)==costs[i][k],'invalid plan edge')
        X[i][k]=units
    need(canonical_plan(M,X)==plan,'noncanonical plan')
    demand_used=list(map(sum,X));cap_used=[sum(row[j] for row in X) for j in range(len(pools))]
    need(demand_used==demand and all(a<=b for a,b in zip(cap_used,cap)),'primal balances')
    units=sum(demand_used);cost=sum(Q*costs[i][j] for i,row in enumerate(X) for j,Q in enumerate(row) if Q)
    need(type(cert['cost']) is int and type(cert['units']) is int and (cert['cost'],cert['units'])==(cost,units),'objective')
    reduced=[]
    for u,v,bound,c,(i,j) in edges:
        flow=demand[j] if i==-1 else cap_used[i] if j==-1 else X[i][j]
        need(0<=flow<=bound,'arc capacity')
        if flow<bound: reduced.append(c+p[u]-p[v])
        if flow>0: reduced.append(-c+p[v]-p[u])
    need(reduced and min(reduced)>=0,'negative reduced-cost residual edge')
    return dict(optimal=True,units=units,cost=cost,usage=cap_used,residual_arcs=len(reduced),
                min_reduced_cost=min(reduced),plan_sha256=sha(plan),certificate_sha256=sha(cert_raw))

def main():
    report=verify(*(read_named(n) for n in ('capacity','jobs','plan','certificate')))
    print(exact_json(report).decode().strip())

if __name__=='__main__':
    main()
