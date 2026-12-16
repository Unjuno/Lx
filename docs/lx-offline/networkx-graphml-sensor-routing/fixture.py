"""Build authentic deterministic GraphML with no NetworkX dependency."""
from pathlib import Path
from xml.etree import ElementTree as ET

G="http://graphml.graphdrawing.org/xmlns"
KEYS=(("scenario","graph","string"),("units","graph","string"),("node_role","node","string"),
      ("terminal","node","boolean"),("delay_us","edge","long"),("enabled","edge","boolean"))
NODES=[("S","root",False),("A","relay",False),("B","relay",False),("T","sample",True),("U","sample",True)]
EDGES=[("S","A","e0",10,True),("S","A","e1",3,True),("S","B","e2",1,False),
       ("A","B","e3",0,True),("A","T","e4",9,True),("B","T","e5",4,True),("T","U","e6",1,False)]

def make(ns=NODES,edges=EDGES):
    r=ET.Element("graphml",{"xmlns":G})
    for key,whole,ty in KEYS:
        ET.SubElement(r,"key",{"id":key,"for":whole,"attr.name":key,"attr.type":ty})
    g=ET.SubElement(r,"graph",{"edgedefault":"directed"})
    def data(k,name,value):ET.SubElement(k,"data",{"key":name}).text=str(value).lower() if type(value) is bool else str(value)
    data(g,"scenario","sensor-latency");data(g,"units","microseconds")
    for name,role,t in ns:
        n=ET.SubElement(g,"node",{"id":name})
        data(n,"node_role",role);data(n,"terminal",t)
    for a,b,key,d,e in edges:
        x=ET.SubElement(g,"edge",dict(source=a,target=b,id=key))
        data(x,"delay_us",d);data(x,"enabled",e)
    return ET.tostring(r,encoding="utf-8")
if __name__=="__main__":Path("input.graphml").write_bytes(make())
