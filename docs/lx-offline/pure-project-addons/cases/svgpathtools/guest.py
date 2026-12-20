import importlib.metadata
import json
import numpy
import svgpathtools as svg
from svgpathtools import Line, QuadraticBezier
assert importlib.metadata.version('svgpathtools') == '1.8.0'
assert svg.__file__.startswith('/work/project.zip/svgpathtools/')
p=svg.parse_path('M 0 0 L 3 4 M 10 0 Q 11 2 12 0')
assert len(p)==2 and type(p[0]) is Line and type(p[1]) is QuadraticBezier
points=[p[1].point(t) for t in (.25,.5,.75)]
print(json.dumps({"version":"1.8.0","numpy":numpy.__version__,"types":[type(s).__name__ for s in p],
                  "bbox":p.bbox(),"lengths":[s.length() for s in p],"total":p.length(),
                  "points":[[z.real,z.imag] for z in points]},sort_keys=True,allow_nan=False))
