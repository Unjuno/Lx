"""Data-integrity negative controls; operate only on this saved test workbook."""
from base64 import b64decode,b64encode
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
from xml.etree import ElementTree as E
from zipfile import ZipFile
import zlib

oracle=runpy.run_path(str(Path(__file__).with_name("oracle.py")))
verify=oracle["verify"]


def refuse(value):
    try:
        verify(value)
    except (ValueError,TypeError,KeyError):
        return 1
    raise AssertionError("wrong workbook accepted")


def repack(raw,coord,kind,value):
    with ZipFile(BytesIO(raw)) as source:
        out=BytesIO()
        with ZipFile(out,"w") as target:
            for item in source.infolist():
                data=source.read(item)
                if item.filename=="xl/worksheets/sheet1.xml":
                    root=E.fromstring(data)
                    S=oracle["S"]
                    cell=next(c for c in root.iter(S+"c") if c.get("r")==coord)
                    cell.set("t",kind)
                    if kind=="n":
                        cell.find(S+"v").text=value
                    else:
                        for child in list(cell):
                            cell.remove(child)
                        E.SubElement(E.SubElement(cell,S+"is"),S+"t").text=value
                    data=E.tostring(root,encoding="utf-8")
                target.writestr(item,data)
        return out.getvalue()


def test(envelope):
    verify(envelope)
    original,_=oracle["recover"](envelope)
    dictionary=oracle["expand"](b64decode(oracle["THEME"], validate=True),10140)
    rejected=0
    for coord,kind,value in (
        ("A1","inlineStr","Not LX"),("B1","inlineStr","42"),("D1","n","0"),
        ("A3","inlineStr","B"),("B3","inlineStr","6"),("C3","n","0"),
        ("D3","n","2.01"),("E3","n","2"),("F3","n","0.99"),
        ("B4","n","5"),("C4","n","-2"),("D4","inlineStr","0.5"),
        ("E4","n","0.75"),("F4","n","1"),
    ):
        content=repack(original,coord,kind,value)
        comp=zlib.compressobj(level=9,zdict=dictionary)
        altered=deepcopy(envelope)
        altered.update(bytes=len(content),sha256=sha256(content).hexdigest(),
                       file=b64encode(comp.compress(content)+comp.flush()).decode("ascii"))
        rejected+=refuse(altered)
    for key in envelope:
        altered=deepcopy(envelope)
        del altered[key]
        rejected+=refuse(altered)
    return rejected


if __name__=="__main__":
    print(json.dumps({"mutations_rejected":test(json.load(sys.stdin))}))
