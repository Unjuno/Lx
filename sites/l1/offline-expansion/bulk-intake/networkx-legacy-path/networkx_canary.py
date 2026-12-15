"""Exact archived LX operation: four-node path graph with a no-path control."""
import json
from importlib.metadata import version
from zipimport import zipimporter

import networkx as nx

assert nx.__version__ == version("networkx") == "3.7"
assert isinstance(nx.__loader__, zipimporter)
assert nx.__loader__.archive == "/usr/local/lib/python315.zip"
graph = nx.path_graph(4)
edges = sorted(tuple(sorted(edge)) for edge in graph.edges)
assert edges == [(0, 1), (1, 2), (2, 3)]
length = nx.shortest_path_length(graph, 0, 3)
path = nx.shortest_path(graph, 0, 3)
assert length == 3 and path == [0, 1, 2, 3]
graph.remove_edge(1, 2)
try:
    nx.shortest_path_length(graph, 0, 3)
except nx.NetworkXNoPath:
    disconnected = True
else:
    raise AssertionError("disconnected graph returned a path")
print(json.dumps({"disconnected_raises":disconnected,"edges":edges,"length":length,
                  "networkx":nx.__version__,"path":path},sort_keys=True,separators=(",",":")))
