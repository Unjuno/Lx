import json,random
from job import process
from oracle import verify
from fixture import make,NODES,EDGES

rng=random.Random(923)
seen=0
for i in range(33):
    edges=[]
    for j in range(i%8):
        u,v=rng.sample([row[0] for row in NODES],2)
        edges.append((u,v,'e'+str(j),rng.randrange(16),rng.choice([True,False])))
    g=make(NODES,edges)
    got=verify(g,process(g))
    assert got['directed_edges']==len(edges)
    seen+=len(edges)
p=make()
bad=[p.replace(b"directed",b"undirected"),p.replace(b"microseconds",b"seconds"),
     make(NODES+NODES[:1],EDGES),make(NODES,EDGES+[EDGES[0]]),
     make(NODES,[("S","S","e9",0,True)]),make(NODES,[("S","X","e9",0,True)]),
     make(NODES,[("S","A","e9",-1,True)]),p.replace(b'true</',b'yes</'),
     p.replace(b"node_role",b"role"),b'<!DOCTYPE bad>'+p, b'<?xml version="1.0"?>'+p,
     p.replace(b"sensor-latency",b"sensor&amp;latency")]
for b in bad:
    try:process(b)
    except ValueError:pass
    else:raise AssertionError("invalid graph admitted")
print(json.dumps(dict(host_cases=33,host_edges=seen,refused=len(bad),pinned=verify(p,process(p))),sort_keys=True,indent=2))
