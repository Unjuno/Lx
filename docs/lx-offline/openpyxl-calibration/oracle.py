"""Decode a saved XLSX, verify OOXML types and fit independently with exact rationals."""
from base64 import b64decode
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json
import math
import sys
from xml.etree import ElementTree as ET
from zipfile import ZIP_STORED, ZipFile
import zlib

# Only the MIT-licensed default theme string from openpyxl 3.1.5.
# This is a preset DEFLATE dictionary, not the generated workbook.
THEME = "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"
THEME_SHA = "d15e8ebf78ef7b9720839d7ae8fdc81a7df5bc24706d8e137df61a5683c358d9"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
HEADER = ("sensor","n","intercept","slope","residual_variance","r_squared")
COUNTS = {
    "A": ([0,1,2,3,4,5], [2,1,6,6,11,10]),
    "B": ([-2,-1,0,1,2,3], [Fraction(-7,2),Fraction(-9,2),Fraction(-5,2),
                             Fraction(-5,2),-2,Fraction(-3,2)]),
}


def require(ok,label):
    if not ok:
        raise ValueError(label)


def expand(data,size,dictionary=None):
    opt = {} if dictionary is None else {"zdict":dictionary}
    stream = zlib.decompressobj(**opt)
    decoded = stream.decompress(data,size+1)
    require(len(decoded)==size and stream.eof and not stream.unused_data and not stream.unconsumed_tail,
            "DEFLATE envelope")
    return decoded


def recover(receipt):
    require(set(receipt)=={"o","e","n","excluded","sha256","bytes","dict_sha256","file"}, "envelope keys")
    require(receipt["o"]=="3.1.5" and receipt["e"]=="2.0.0"
            and type(receipt["n"]) is int and receipt["n"]==2
            and type(receipt["excluded"]) is int and receipt["excluded"]==2, "header")
    size, wire = receipt["bytes"], receipt["file"]
    require(type(size) is int and 1024<=size<=65536 and type(wire) is str and 1<=len(wire)<=3800,
            "sizes")
    theme = expand(b64decode(THEME, validate=True), 10140)
    require(sha256(theme).hexdigest()==THEME_SHA==receipt["dict_sha256"], "dictionary")
    raw = expand(b64decode(wire,validate=True),size,dictionary=theme)
    require(sha256(raw).hexdigest()==receipt["sha256"], "workbook bytes")
    with ZipFile(BytesIO(raw)) as book:
        members = book.infolist()
        require(len(members)==9 and len({m.filename for m in members})==len(members)
                and all(m.compress_type==ZIP_STORED and 0<m.file_size<=65536 for m in members), "OOXML parts")
        require(book.read("xl/theme/theme1.xml")==theme and book.testzip() is None, "saved zip")
        doc = ET.fromstring(book.read("xl/workbook.xml"))
        require([n.get("name") for n in doc.iter(S+"sheet")]==["Calibration"], "sheet name")
        ws = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
        require(not list(ws.iter(S+"f")), "formulas")
        raw_cells = {}
        for cell in ws.iter(S+"c"):
            coord = cell.attrib["r"]
            require(coord not in raw_cells, "duplicate coordinate")
            t = cell.attrib.get("t")
            if t=="inlineStr":
                require(cell.find(S+"is").find(S+"t") is not None, "text value")
                raw_cells[coord]=("text",cell.find(S+"is").findtext(S+"t"))
            elif t=="n":
                text = cell.findtext(S+"v")
                require(text is not None and 1<=len(text)<=32, "numeric string")
                raw_cells[coord]=("number",Fraction(text))
            else:
                raise ValueError("unexpected OOXML cell type")
    return raw, raw_cells


def exact_fit(x,y):
    # Normal equations and determinant, independently of the guest's centered sums.
    n = len(x)
    sx, sy = sum(x), sum(y)
    q = sum(c*c for c in x)
    xy = sum(i*j for i,j in zip(x,y,strict=True))
    slope = Fraction(n*xy-sx*sy,n*q-sx*sx)
    intercept = Fraction(sy-slope*sx,n)
    error = sum((j-intercept-slope*i)**2 for i,j in zip(x,y,strict=True))
    yy = sum(j*j for j in y)-Fraction(sy*sy,n)
    return (n, intercept, slope, Fraction(error,n-2), 1-error/yy)


def verify(data):
    raw, cells = recover(data)
    head = {"A1":("text","LX"),"B1":("number",42),"C1":("text","excluded"),"D1":("number",2)}
    head.update({f"{column}2":("text",value) for column,value in zip("ABCDEF",HEADER,strict=True)})
    require(all(cells.get(key)==value for key,value in head.items()) and len(cells)==22, "summary layout")
    output = {}
    for index,(sensor,(x,y)) in enumerate(COUNTS.items(),3):
        require(cells[f"A{index}"]==("text",sensor), "sensor label")
        exact = exact_fit(x,y)
        for column,target in zip("BCDEF",exact,strict=True):
            stored_type,value = cells[f"{column}{index}"]
            require(stored_type=="number" and math.isclose(float(value),float(target), rel_tol=1e-13, abs_tol=1e-13),
                    "numeric cell")
        output[sensor] = [str(v) for v in exact]
    return dict(sheet="Calibration", cells=len(cells), numeric_cells=12, text_cells=10, fits=output,
                read_rows=14, used=12, excluded=2, workbook_sha256=sha256(raw).hexdigest())


if __name__ == "__main__":
    print(json.dumps(verify(json.load(sys.stdin)),sort_keys=True))
