"""Compute two minimum-cost transports with unchanged demand and a single bottleneck."""
from hashlib import sha256
import json
import os

import networkx as nx

INPUT_BYTES=203
INPUT_SHA="fd6584d7ec1e358e2e6075f5b50eb83779890ee363f78c94248d7f9dd5889e91"
OUT="flow-summary"
CAP=1024
VERSION="3.7"


def scenario(problem, restricted):
    graph=nx.DiGraph()
    for node,demand in problem["nodes"]:
        graph.add_node(node,demand=demand)
    bottleneck=problem["variant"]
    for origin,dest,capacity,weight in problem["edges"]:
        cap=bottleneck["capacity"] if restricted and [origin,dest]==bottleneck["edge"] else capacity
        graph.add_edge(origin,dest,capacity=cap,weight=weight)
    cost,flows=nx.network_simplex(graph)
    edge_flow=[]
    balance=dict.fromkeys(graph,0)
    weighted=0
    for origin,dest,_,weight in problem["edges"]:
        x=flows[origin][dest]
        if type(x) is not int or not 0<=x<=graph[origin][dest]["capacity"]:
            raise ValueError("network simplex violated integer capacity")
        edge_flow.append(x)
        balance[origin]-=x
        balance[dest]+=x
        weighted+=weight*x
    if type(cost) is not int or cost!=weighted or balance!=dict(problem["nodes"]):
        raise ValueError("network simplex did not meet fixed balances/cost")
    return {"cost":cost,"edge_flow":edge_flow}


def solve(raw):
    if len(raw)!=INPUT_BYTES or sha256(raw).hexdigest()!=INPUT_SHA:
        raise ValueError("fixed flow input")
    if nx.__version__!=VERSION:
        raise ValueError("unexpected NetworkX version")
    p=json.loads(raw)
    if p["schema"]!="lx.flow.fixed-network/v1" or sum(n for _,n in p["nodes"])!=0:
        raise ValueError("fixed integer flow schema")
    result={"schema":"lx.flow.fixed-result/v1","networkx":nx.__version__,"input_sha256":INPUT_SHA,
            "units_sent":sum(v for _,v in p["nodes"] if v>0),
            "edge_order":[edge[:2] for edge in p["edges"]],
            "scenarios":{"baseline":scenario(p,False),"restricted":scenario(p,True)}}
    return (json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode("ascii")


def run_named(input_path,fd_json):
    fds=json.loads(fd_json)
    if type(fds) is not dict or set(fds)!={OUT} or type(fds[OUT]) is not int or fds[OUT]<3:
        raise ValueError("fixed flow output descriptor")
    with open(input_path,"rb") as stream:
        result=solve(stream.read(INPUT_BYTES+1))
    if not 0<len(result)<=CAP:
        raise ValueError("fixed flow result cap")
    sent=0
    while sent<len(result):
        n=os.write(fds[OUT],result[sent:])
        if not 0<n<=len(result)-sent:
            raise OSError("short flow output")
        sent+=n


if __name__=="__main__":
    run_named("/work/input-flow-network.bin",os.environ["L1_OUTPUT_FDS"])
