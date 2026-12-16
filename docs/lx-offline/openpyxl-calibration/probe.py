"""Data-only XLSX → grouped calibration → a fresh typed XLSX, all in memory."""
from base64 import b64encode
from datetime import datetime
from hashlib import sha256
from io import BytesIO
import json
import math
import os
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo
import zlib

os.environ["OPENPYXL_LXML"] = "False"
os.environ["OPENPYXL_DEFUSEDXML"] = "False"
if sys.platform == "wasi":
    sys.path[:0] = ["/work/project.zip", "/work/dependencies.zip"]

import et_xmlfile
import openpyxl
from openpyxl import Workbook, load_workbook
from openpyxl.drawing.spreadsheet_drawing import SpreadsheetDrawing
from openpyxl.worksheet._writer import WorksheetWriter
from openpyxl.writer.excel import ExcelWriter
from openpyxl.writer.theme import theme_xml
from openpyxl.xml.functions import xmlfile

DICT_PIN = "d15e8ebf78ef7b9720839d7ae8fdc81a7df5bc24706d8e137df61a5683c358d9"

SHA = (
    "217d2e261ddef36ce5b2afd45caa6143f86d151cd77c8bb5a39d6821583f1e1f",
    "7e71d2338bb5cf3315a82c9db1d95b90e43aca4985a8a4f761d05aa29ea4629e",
)
HEADER = ("sensor", "reference", "reading", "include")
BASE = "[Content_Types].xml", "_rels/.rels", "xl/workbook.xml", "xl/_rels/workbook.xml.rels", "xl/worksheets/sheet1.xml"
OPTIONAL = "docProps/app.xml", "docProps/core.xml", "xl/styles.xml", "xl/theme/theme1.xml", "xl/sharedStrings.xml"
SHEET = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
TAGS = {SHEET+c for c in ("f", "mergeCells", "drawing", "hyperlinks", "conditionalFormatting", "dataValidations")}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def check_simple_xlsx(data):
    """Check one small plain-sheet transport before invoking the data-only reader."""
    require(type(data) is bytes and 0 < len(data) <= 65536, "byte limit")
    with ZipFile(BytesIO(data)) as zipped:
        entries = zipped.infolist()
        names = {item.filename for item in entries}
        require(set(BASE) <= names <= set(BASE+OPTIONAL) and len(entries) == len(names), "parts")
        require(sum(m.file_size for m in entries) <= 262144 and all(
            0 < m.file_size <= 65536 and m.compress_type in (ZIP_STORED, ZIP_DEFLATED)
            and not m.flag_bits & 1 for m in entries), "member limit")
        for entry in entries:
            text = zipped.read(entry).decode("utf-8", errors="strict")
            require("<!DOCTYPE" not in text and "<!ENTITY" not in text, "unexpected XML declaration")
            root = ET.fromstring(text)
            if entry.filename.endswith(".rels"):
                require(all(e.attrib.get("TargetMode", "Internal") == "Internal" for e in root), "external reference")
            if entry.filename == "xl/worksheets/sheet1.xml":
                require(not any(e.tag in TAGS for e in root.iter()), "not plain measurements")
                stored = root.findall(SHEET+"sheetData")
                require(len(stored) == 1, "sheet data")
                prior = 0
                for row in stored[0]:
                    index = row.attrib.get("r", "")
                    require(row.tag == SHEET+"row" and re.fullmatch(r"[1-9][0-9]{0,2}", index)
                            and prior < int(index) <= 129, "row range")
                    prior = int(index)
                    columns = [c.attrib.get("r", "") for c in row]
                    require(1 <= len(columns) <= 4 and len(columns) == len(set(columns))
                            and all(c.tag == SHEET+"c" and ref in {f"{col}{index}" for col in "ABCD"}
                                    for c,ref in zip(row,columns,strict=True)), "cell range")


def read_input(data):
    check_simple_xlsx(data)
    book = load_workbook(BytesIO(data), read_only=True, data_only=True, keep_links=False)
    try:
        require(book.sheetnames == ["Measurements"], "sheet names")
        ws = book["Measurements"]
        # Do not trust an optional sheet dimension header to hide stored rows.
        ws.reset_dimensions()
        values = ws.values
        require(next(values, None) == HEADER, "columns")
        rows = []
        for row in values:
            require(len(row) == 4, "row shape")
            name, x, y, include = row
            require(type(name) is str and re.fullmatch(r"[A-Z][A-Z0-9_]{0,7}", name), "sensor")
            require(all(type(v) in (int,float) and math.isfinite(v) and abs(v) <= 1000000 for v in (x,y)),
                    "measurement types")
            require(type(include) is bool, "include must be a Boolean cell")
            rows.append((name,x,y,include))
        require(1 <= len(rows) <= 128, "row count")
        return rows
    finally:
        book.close()


def calibrate(rows):
    grouped, excluded = {}, 0
    for name,x,y,include in rows:
        if include:
            grouped.setdefault(name, []).append((x,y))
        else:
            excluded += 1
    require(1 <= len(grouped) <= 8, "sensor count")
    table = []
    for name, pairs in sorted(grouped.items()):
        n = len(pairs)
        require(n >= 3, "need three readings")
        xbar = math.fsum(x for x,y in pairs) / n
        ybar = math.fsum(y for x,y in pairs) / n
        xx = math.fsum((x-xbar)**2 for x,y in pairs)
        syy = math.fsum((y-ybar)**2 for x,y in pairs)
        require(xx > 0 and syy > 0, "constant reference or measurement")
        slope = math.fsum((x-xbar)*(y-ybar) for x,y in pairs)/xx
        intercept = ybar - slope*xbar
        residual = math.fsum(((y-ybar) - slope*(x-xbar))**2 for x,y in pairs)
        table.append((name,n,intercept,slope,residual/(n-2),1-residual/syy))
    return excluded, table


class StoredWorkbook(ZipFile):
    """Use stable timestamps and store members so one outer DEFLATE can share patterns."""
    def writestr(self, member, payload, **unused):
        require(type(member) is str, "unexpected ZIP member API")
        info = ZipInfo(member, (1980,1,1,0,0,0))
        info.create_system = 3
        info.external_attr = 0o100444 << 16
        super().writestr(info, payload, ZIP_STORED)


class MemoryExcelWriter(ExcelWriter):
    """Keep the genuine worksheet serializer; replace its temporary-file sink only."""
    def write_worksheet(self, ws):
        require(not ws._charts and not ws._images and not ws._comments
                and not ws._hyperlinks and not self.workbook.write_only, "plain worksheet only")
        ws._drawing = SpreadsheetDrawing()
        output = BytesIO()
        writer = WorksheetWriter(ws, out=output)
        writer.write()
        ws._rels = writer._rels
        self._archive.writestr(ws.path[1:], output.getvalue())
        self.manifest.append(ws)


OUTPUT_HEADER = ("sensor","n","intercept","slope","residual_variance","r_squared")


def render(excluded, table):
    book = Workbook()
    w = book.active
    w.title = "Calibration"
    book.properties.creator = "LX"
    book.properties.created = book.properties.modified = datetime(2000,1,1)
    w.append(("LX",42,"excluded",excluded))
    w.append(OUTPUT_HEADER)
    for row in table:
        w.append(row)
    output = BytesIO()
    MemoryExcelWriter(book, StoredWorkbook(output, "w", allowZip64=False)).save()
    return output.getvalue()


def recover_fresh(raw, excluded, expected):
    book = load_workbook(BytesIO(raw), read_only=True, data_only=True, keep_links=False)
    try:
        require(book.sheetnames == ["Calibration"], "output sheet")
        prefix, header, *rows = list(book["Calibration"].values)
        require(prefix[:4] == ("LX",42,"excluded",excluded) and type(prefix[1]) is int
                and type(prefix[3]) is int and header == OUTPUT_HEADER, "output header")
        for row, intended in zip(rows, expected, strict=True):
            require(row[:2] == intended[:2] and type(row[0]) is str and type(row[1]) is int, "output identifier")
            require(all(type(a) in (int,float) and math.isclose(a,b, rel_tol=1e-12,abs_tol=1e-12)
                        for a,b in zip(row[2:], intended[2:], strict=True)), "output numeric type")
        return rows
    finally:
        book.close()


def report(inputs):
    require(type(inputs) in (tuple,list) and 1 <= len(inputs) <= 2, "input count")
    rows = [row for data in inputs for row in read_input(data)]
    excluded, table = calibrate(rows)
    output = render(excluded,table)
    recover_fresh(output,excluded,table)
    return output,excluded,table


def main():
    require(openpyxl.__version__ == "3.1.5" and et_xmlfile.__version__ == "2.0.0", "versions")
    require("project.zip/" in openpyxl.__file__ and "dependencies.zip/" in et_xmlfile.__file__,
            "package origins")
    require(not openpyxl.LXML and not openpyxl.DEFUSEDXML
            and xmlfile.__module__.startswith("et_xmlfile"), "XML backend")
    with ZipFile("/work/dependencies.zip" if sys.platform == "wasi" else "dependencies.zip") as dep:
        inputs = [dep.read(f"fixtures/run-{i}.xlsx") for i in (1,2)]
    require(tuple(sha256(raw).hexdigest() for raw in inputs) == SHA, "pinned workbooks")
    output,excluded,table = report(inputs)
    dictionary = theme_xml.encode("utf-8") if isinstance(theme_xml,str) else theme_xml
    require(sha256(dictionary).hexdigest() == DICT_PIN, "OOXML dictionary")
    transport = zlib.compressobj(level=9, zdict=dictionary)
    wire = transport.compress(output) + transport.flush()
    print(json.dumps(dict(o=openpyxl.__version__,e=et_xmlfile.__version__, n=len(inputs),
                          excluded=excluded, sha256=sha256(output).hexdigest(),
                          bytes=len(output), dict_sha256=DICT_PIN, file=b64encode(wire).decode("ascii")),
                     sort_keys=True,separators=(",", ":"),allow_nan=False))


if __name__ == "__main__":
    main()
