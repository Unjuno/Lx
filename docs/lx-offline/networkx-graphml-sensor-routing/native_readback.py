"""Read back the exact offline graph with the local, unmodified wheel."""
import json,sys,hashlib,base64
from io import BytesIO
import networkx as nx

v=json.load(sys.stdin)
r=base64.b64decode(v['base64'],validate=True)
assert hashlib.sha256(r).hexdigest()==v["graphml_sha256"]
assert nx.__version__=="3.7"
G=nx.read_graphml(BytesIO(r),edge_key_type=str,force_multigraph=True)
assert G.is_directed() and G.is_multigraph() and G.number_of_edges()==7 and len(G['S']['A'])==2
assert G.graph['units']=='microseconds' and G['A']['B']['e3']['delay_us']==0
assert G['S']['B']['e2']['enabled'] is False and G['T']['U']['e6']['enabled'] is False
vals=[(n,x['reachable'],x.get('minimum_delay_us')) for n,x in G.nodes(data=True)]
assert vals==[("S",True,0),("A",True,3),("B",True,3),("T",True,7),("U",False,None)]
print(json.dumps(dict(reader=nx.read_graphml.__module__,version=nx.__version__,vertices=vals,graphml_sha256=v["graphml_sha256"]),sort_keys=True))
