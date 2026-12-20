import importlib.metadata
import io
import json
import math
import svgelements as svg

VERSION="1.9.6"
assert importlib.metadata.version("svgelements")==VERSION
assert svg.__file__.startswith("/work/project.zip/svgelements/")
DOC="""<svg xmlns="http://www.w3.org/2000/svg" width="40" height="50" viewBox="0 0 40 50">
<g transform="%s">
<rect id="R" x="1" y="2" width="3" height="4" transform="rotate(90)"/>
<circle id="C" cx="2" cy="3" r="1.5"/>
<path id="P" d="M0,0L0,2L3,2" transform="translate(-3 4) skewX(45)"/>
</g>
</svg>"""
TRANSFORMS=("translate(10 20) scale(2 3)","matrix(-1 0 0 2 1 4)")
CLASSES={"R":svg.Rect,"C":svg.Circle,"P":svg.Path}
cases=[]
for transform in TRANSFORMS:
    parsed=svg.SVG.parse(io.StringIO(DOC%transform),reify=True)
    objects={}
    for e in parsed.elements():
        id=getattr(e,"id",None)
        if id not in CLASSES:continue
        assert id not in objects and type(e) is CLASSES[id]
        bounds=[float(x) for x in e.bbox()]
        assert len(bounds)==4 and all(map(math.isfinite,bounds))
        objects[id]={"type":type(e).__name__,"bbox":bounds}
    assert set(objects)==set(CLASSES)
    cases.append({"transform":transform,"objects":objects})
print(json.dumps({"schema":"lx.svg-affine-boxes/v1","version":VERSION,"cases":cases},
                 sort_keys=True,separators=(",",":"),allow_nan=False))
