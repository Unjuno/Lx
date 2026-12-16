"""Independent GraphML semantics and exact Bellman-Ford integer reference."""
import base64,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
P="{http://graphml.graphdrawing.org/xmlns}"
def graph(raw,out=False):
    z=ET.fromstring(raw)
    assert z.tag==P+"graphml"
    definitions={a.attrib["id"]:(a.attrib["attr.name"],a.attrib["for"],a.attrib["attr.type"]) for a in z.findall(P+"key")}
    base={"scenario":("graph","string"),"units":("graph","string"),"node_role":("node","string"),
          "terminal":("node","boolean"),"delay_us":("edge","long"),"enabled":("edge","boolean")}
    if out:base.update(reachable=("node","boolean"),minimum_delay_us=("node","long"))
    # No missing keys may be encoded if input topology does not use them.
    types={name:(domain,kind) for name,domain,kind in definitions.values()}
    assert set(types)<=set(base) and all(base[k]==v for k,v in types.items())
    root=z.find(P+"graph"); assert root.attrib["edgedefault"]=="directed"
    def unpack(el):
        k={}
        for d in el.findall(P+"data"):
            name,scope,ty=definitions[d.attrib["key"]]
            assert scope==el.tag.split("}")[1] and name not in k
            t=d.text
            if ty=="boolean":assert t in ("true","false");t=t=="true"
            if ty=="long":assert t==str(int(t));t=int(t)
            k[name]=t
        return k
    meta=unpack(root)
    nodes=[(n.attrib["id"],unpack(n)) for n in root.findall(P+"node")]
    edges=[(e.attrib["id"],e.attrib["source"],e.attrib["target"],unpack(e)) for e in root.findall(P+"edge")]
    assert meta=={"scenario":"sensor-latency","units":"microseconds"} and len(nodes)==len(dict(nodes))
    assert len({e[0] for e in edges})==len(edges)
    return meta,nodes,edges

def verify(src,r):
    output=base64.b64decode(r["base64"],validate=True)
    assert r["graphml_sha256"]==hashlib.sha256(output).hexdigest() and r["input_sha256"]==hashlib.sha256(src).hexdigest()
    meta,n,e=graph(src)
    m,n2,e2=graph(output,True)
    assert meta==m and [x[0] for x in n]==[x[0] for x in n2]
    assert len(e)==len(e2) and {t[0]:t[1:] for t in e}=={t[0]:t[1:] for t in e2}
    d={"S":0}
    for i in range(len(n)-1):
        updated=dict(d)
        for _,a,b,values in e:
            w=values["delay_us"]; enabled=values["enabled"]
            assert type(w) is int and type(enabled) is bool
            if enabled and a in d and (b not in updated or d[a]+w<updated[b]):
                updated[b]=d[a]+w
        if d==updated:break
        d=updated
    for ((k,src_attrs),(x,attrs)) in zip(n,n2):
        assert k==x and type(src_attrs["terminal"]) is bool and attrs.pop("reachable") is (k in d)
        if k in d:
            v=attrs.pop("minimum_delay_us")
            assert type(v) is int and v==d[k]
        else:assert "minimum_delay_us" not in attrs
        assert attrs==src_attrs
    p={}
    for row in e:
        p[(row[1],row[2])]=p.get((row[1],row[2]),0)+1
    return dict(graphml_sha256=r["graphml_sha256"],bytes=len(output),units=m["units"],
                ordered_nodes=[x[0] for x in n],signed_shortest_delays={name:d.get(name) for name,_ in n},
                directed_edges=len(e),parallel_connections=sum(v>1 for v in p.values()),
                enabled_zero=[i for i,_,_,a in e if a["enabled"] and a["delay_us"]==0],
                disabled=[i for i,_,_,a in e if not a["enabled"]])

if __name__=="__main__":
    print(json.dumps(verify(Path("input.graphml").read_bytes(),json.load(sys.stdin)),sort_keys=True))
