"""Read, analyze and round-trip a bounded GraphML using genuine NetworkX."""
from io import BytesIO
from hashlib import sha256
from base64 import b64decode,b64encode
import json,sys,re
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import networkx as nx

G="{http://graphml.graphdrawing.org/xmlns}"
KEYS={"scenario":("graph","string"),"units":("graph","string"),"node_role":("node","string"),
      "terminal":("node","boolean"),"delay_us":("edge","long"),"enabled":("edge","boolean")}
ID=re.compile(r"[A-Z][A-Z0-9]{0,5}")
EID=re.compile(r"e[0-9]{1,3}")
def need(ok,why):
    if not ok:raise ValueError(why)

def guard(raw):
    need(0<len(raw)<=8192 and b"<!" not in raw and b"<?" not in raw and b"&" not in raw,
         "bounded GraphML without declarations/entities")
    root=ET.fromstring(raw.decode('ascii'))
    need(root.tag==G+'graphml' and not root.attrib,"GraphML root")
    items=list(root)
    need(len(items)==7 and items[-1].tag==G+"graph","exact key/graph shape")
    declared={}
    for item in items[:-1]:
        a=item.attrib
        need(item.tag==G+'key' and not len(item) and set(a)=={"id","for","attr.name","attr.type"} and
             a["id"]==a["attr.name"] and a["id"] not in declared,"GraphML schema keys")
        declared[a["id"]]=a["for"],a["attr.type"]
    need(declared==KEYS,"unexpected key type")
    g=items[-1]
    need(g.attrib=={"edgedefault":"directed"},"directed graph only")
    def take(tag,keys):
        m={}
        for x in tag:
            need(x.tag==G+"data" and set(x.attrib)=={"key"} and not len(x) and x.attrib["key"] not in m,"exact scalar data")
            m[x.attrib["key"]]=x.text
        need(set(m)==set(keys),"unexpected attribute set")
        return m
    nodes={};edges=set(); n,e=[],[];meta=[]
    for item in g:
        if item.tag==G+"node":n.append(item)
        elif item.tag==G+"edge":e.append(item)
        else:meta.append(item)
    need(1<=len(n)<=12 and len(e)<=22 and len(meta)==2 and list(g)==meta+n+e,"bounded canonical element order")
    m=ET.Element("meta");m.extend(meta)
    need(take(m,["scenario","units"])=={"scenario":"sensor-latency","units":"microseconds"},"metadata")
    for x in n:
        name=x.attrib.get("id","")
        need(set(x.attrib)=={"id"} and ID.fullmatch(name) and name not in nodes,"node id")
        data=take(x,["node_role","terminal"])
        need(data["node_role"] in {"root","relay","sample"} and data["terminal"] in {"true","false"},"node types")
        nodes[name]=data["node_role"]
    need(nodes.get("S")=="root" and list(nodes.values()).count("root")==1,"source node S")
    for x in e:
        a=x.attrib;id_=a.get("id","")
        need(set(a)=={"id","source","target"} and a["source"] in nodes and a["target"] in nodes and
             EID.fullmatch(id_) and id_ not in edges and a["source"]!=a["target"],"edge IDs")
        edges.add(id_)
        d=take(x,["delay_us","enabled"])
        need(re.fullmatch(r"(?:0|[1-9][0-9]{0,5})",d["delay_us"] or "") and d["enabled"] in {"true","false"},"edge attributes")
    return len(n),len(e)

def process(raw):
    n,e=guard(raw)
    need(nx.__version__=="3.7" and (sys.platform!="wasi" or
         "python315.zip/networkx/__init__.py" in nx.__file__),"unexpected archive NetworkX version/origin")
    g=nx.read_graphml(BytesIO(raw),edge_key_type=str,force_multigraph=True)
    need(isinstance(g,nx.MultiDiGraph) and g.number_of_nodes()==n and g.number_of_edges()==e,"typed NetworkX graph")
    effective=nx.subgraph_view(g,filter_edge=lambda u,v,k:g[u][v][k]["enabled"] is True)
    distances=nx.single_source_dijkstra_path_length(effective,"S",weight="delay_us")
    for node,attrs in g.nodes(data=True):
        attrs["reachable"]=node in distances
        if attrs["reachable"]:attrs["minimum_delay_us"]=distances[node]
    output=BytesIO()
    nx.write_graphml_xml(g,output,prettyprint=False,named_key_ids=True)
    # Stock XML writer formats bools with str(True), which is not valid
    # XML Schema boolean lexical form. Normalize only the known boolean keys.
    blob=re.sub(rb'(<data key="(?:terminal|reachable|enabled)">)(True|False)(</data>)',
                lambda m:m[1]+m[2].lower()+m[3],output.getvalue())
    check=nx.read_graphml(BytesIO(blob),edge_key_type=str,force_multigraph=True)
    need(list(g.nodes(data=True))==list(check.nodes(data=True)) and
         list(g.edges(data=True,keys=True))==list(check.edges(data=True,keys=True)) and g.graph==check.graph,
         "upstream graph readback")
    return dict(input_sha256=sha256(raw).hexdigest(),graphml_sha256=sha256(blob).hexdigest(),base64=b64encode(blob).decode('ascii'))

def run(path):
    with ZipFile(path) as z,z.open("source.txt") as f:
        raw=b64decode(f.read(10924),validate=True);need(not f.read(1),"input envelope")
    result=json.dumps(process(raw),sort_keys=True,separators=(",",":"))
    need(len(result.encode("ascii"))+1<=4000,"ordinary output envelope")
    print(result)
if __name__=="__main__":run("/work/project.zip")
