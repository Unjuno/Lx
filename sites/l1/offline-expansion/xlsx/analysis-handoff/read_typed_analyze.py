"""Read only one content-pinned 6-part scalar OOXML from a previous LX profile."""
import base64
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZIP_STORED, ZipFile

import numpy as np

DIGEST = "ad3a9979ca81bff1a8c28a4b8a3a3a5a91a13185dd34a34d15d43911061fd7fc"
N = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
LINK = "{http://schemas.openxmlformats.org/package/2006/relationships}"
P = {
    "[Content_Types].xml", "_rels/.rels", "xl/workbook.xml",
    "xl/_rels/workbook.xml.rels", "xl/worksheets/sheet1.xml", "xl/worksheets/sheet2.xml",
}
assert sys.platform == "wasi" and np.__version__ == "2.5.4"
with Path("/work/typed-workbook.b64").open("rb") as f:
    transport = f.read(4109)
assert len(transport) == 4108
raw = base64.b64decode(transport, validate=True)
assert len(raw) == 3080 and hashlib.sha256(raw).hexdigest() == DIGEST
with ZipFile(io.BytesIO(raw)) as package:
    members=package.infolist()
    assert len(members)==6 and {m.filename for m in members}==P
    assert sum(m.file_size for m in members)<=8192
    xml={}
    for m in members:
        assert m.compress_type==ZIP_STORED and not m.flag_bits&1 and 0<m.file_size<=4096
        with package.open(m) as f:
            part=f.read(m.file_size+1)
        assert len(part)==m.file_size and "<!" not in part.decode("utf8")
        xml[m.filename]=ET.fromstring(part)

w=xml["xl/workbook.xml"]
assert w.tag==N+"workbook" and [child.tag for child in w]==[N+"sheets"]
assert [(s.get("name"),s.get(R+"id")) for s in w[0]]==[("Sheet","rId1"),("Results","rId2")]
rels=xml["xl/_rels/workbook.xml.rels"]
assert rels.tag==LINK+"Relationships"
assert [(r.get("Id"),r.get("Target"),r.get("TargetMode")) for r in rels]==[
    ("rId1","worksheets/sheet1.xml",None),("rId2","worksheets/sheet2.xml",None)]
typed_rows={}
counts={"string":0,"integer":0}
for name,i,expected_rows in (("Sheet",1,1),("Results",2,5)):
    root=xml[f"xl/worksheets/sheet{i}.xml"]
    assert root.tag==N+"worksheet" and [v.tag for v in root]==[N+"sheetData"]
    assert len(root[0])==expected_rows
    rows=[]
    for j,row in enumerate(root[0],1):
        assert row.tag==N+"row" and row.attrib=={"r":str(j)} and len(row)==2
        parsed=[]
        for col,c in zip("AB",row,strict=True):
            assert c.tag==N+"c" and set(c.attrib)=={"r","t"} and c.attrib["r"]==f"{col}{j}"
            if c.attrib["t"]=="inlineStr":
                assert [u.tag for u in c]==[N+"is"] and [u.tag for u in c[0]]==[N+"t"]
                assert not list(c[0][0]) and type(c[0][0].text) is str
                parsed.append(c[0][0].text)
                counts["string"]+=1
            else:
                assert c.attrib["t"]=="n" and [u.tag for u in c]==[N+"v"] and not list(c[0])
                assert re.fullmatch(r"-?(0|[1-9][0-9]{0,2})",c[0].text)
                parsed.append(int(c[0].text))
                counts["integer"]+=1
        rows.append(parsed)
    typed_rows[name]=rows
assert typed_rows["Sheet"]==[["LX",42]]
res=typed_rows["Results"]
assert res[0][0]=="sum" and res[1]==["x","d_sum_squares"]
assert all(type(a) is int and type(b) is int for a,b in res[2:])
x, g = np.asarray(res[2:],dtype=np.int64).T
assert int(x.sum())==res[0][1]
A = np.column_stack((np.ones_like(x),x))
G = A.T@A
b = A.T@g
(u,v),(w,z)=G.tolist()
p,q=b.tolist()
det=u*z-v*w
cnum,snum=z*p-v*q,u*q-w*p
assert det>0 and cnum%det==0 and snum%det==0
beta=np.array([cnum//det,snum//det],dtype=np.int64)
resid=A@beta-g
analysis={
    "gram":G.tolist(),"rhs":b.tolist(),"determinant":det,"intercept":int(beta[0]),
    "slope":int(beta[1]),"residual_sum_squares":int(resid@resid),
    "predicted_gradient":(A@beta).tolist(),"samples_sum":int(x.sum()),
}
print(json.dumps(dict(input_bytes=len(raw),input_sha256=DIGEST,format="XLSX/scalar OOXML",
                      dtype=str(x.dtype),typed_rows=typed_rows,cell_types=counts,analysis=analysis,
                      numpy=np.__version__),sort_keys=True,separators=(",",":")))
