"""Exact pandas observation reconciliation exported as a complete, typed XLSX."""
from base64 import b64encode
from datetime import datetime
from hashlib import sha256
from io import BytesIO
import json
import os
from zipfile import ZipFile,ZipInfo,ZIP_STORED
import zlib

os.environ["OPENPYXL_LXML"]="False"
os.environ["OPENPYXL_DEFUSEDXML"]="False"
from openpyxl import Workbook,load_workbook
from openpyxl.drawing.spreadsheet_drawing import SpreadsheetDrawing
from openpyxl.styles import Font,PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet._writer import WorksheetWriter
from openpyxl.writer.excel import ExcelWriter
import openpyxl
import et_xmlfile
import support

DICT_SHA="d4033d455f5007059c9b783f060a8946ffcece5f2d4713809e886090ca02787d"


def require(ok,why):
    if not ok:
        raise ValueError(why)


class StoredWorkbook(ZipFile):
    def writestr(self,member,payload,**unused):
        require(type(member) is str,"unexpected writer API")
        i=ZipInfo(member,(1980,1,1,0,0,0))
        i.create_system=3
        i.external_attr=0o100444<<16
        super().writestr(i,payload,ZIP_STORED)


class MemoryExcelWriter(ExcelWriter):
    def write_worksheet(self,ws):
        require(not ws._charts and not ws._images and not ws._comments and not ws._hyperlinks
                and not self.workbook.write_only,"plain worksheet only")
        ws._drawing=SpreadsheetDrawing()
        output=BytesIO()
        writer=WorksheetWriter(ws,out=output)
        writer.write()
        ws._rels=writer._rels
        self._archive.writestr(ws.path[1:],output.getvalue())
        self.manifest.append(ws)


def render(rows):
    book=Workbook()
    ws=book.active
    ws.title="Reconciled"
    book.properties.creator="LX"
    book.properties.created=book.properties.modified=datetime(2000,1,1)
    ws.freeze_panes="A2"
    ws.append(support.COLUMNS)
    for i,w in enumerate((25,13,13,15,15,17,17,16,16,18,17),1):
        ws.column_dimensions[get_column_letter(i)].width=w
    for cell in ws[1]:
        cell.font=Font(name="Calibri",size=11,bold=True,color="233247")
        cell.fill=PatternFill("solid",fgColor="EAF0F6")
    for row in rows:
        ws.append(row)
    ws.auto_filter.ref=f"A1:K{len(rows)+1}"
    sink=BytesIO()
    MemoryExcelWriter(book,StoredWorkbook(sink,"w",allowZip64=False)).save()
    raw=sink.getvalue()
    require(0<len(raw)<=40000,"typed workbook byte bound")
    return raw


def check_reopened(raw,rows):
    book=load_workbook(BytesIO(raw),read_only=True,data_only=True,keep_links=False)
    try:
        require(book.sheetnames==["Reconciled"],"fresh sheet names")
        got=list(book["Reconciled"].values)
        expected=[support.COLUMNS,*rows]
        require(len(got)==len(expected),"fresh row count")
        for a,b in zip(got,expected):
            require(len(a)==len(b) and all(type(x) is type(y) and x==y for x,y in zip(a,b)),"fresh typed readback")
    finally:
        book.close()


def report(left,right,dictionary):
    require(type(dictionary) is bytes and 0<len(dictionary)<=32768,"dictionary size")
    result=support.analyze(left,right)
    raw=render(result["rows"])
    check_reopened(raw,result["rows"])
    c=zlib.compressobj(9,zlib.DEFLATED,zlib.MAX_WBITS,zdict=dictionary)
    packed=c.compress(raw)+c.flush()
    return dict(schema="LX-XLSX-v1",codec="zlib+dictionary+base64",sheet="Reconciled",
                source_sha256=[sha256(x).hexdigest() for x in (left,right)],
                dictionary_sha256=sha256(dictionary).hexdigest(),xlsx_bytes=len(raw),
                xlsx_sha256=sha256(raw).hexdigest(),payload=b64encode(packed).decode("ascii"),
                rows=len(result["rows"]),pandas=support.pd.__version__,writer=openpyxl.__version__)


def main():
    require(support.pd.__version__=="3.1.0" and openpyxl.__version__=="3.1.5" and
            all("python315.zip/" in m.__file__ for m in (support.pd,openpyxl,et_xmlfile)),
            "official profile module origins")
    require(openpyxl.LXML is False,"stdlib ET/openpyxl writer path")
    with ZipFile("/work/project.zip") as z:
        def get(n,cap):
            i=z.getinfo(n)
            require(0<i.file_size<=cap,"input bounds")
            return z.read(i)
        # The dictionary contains only the static, no-row template.
        import base64
        dictionary=base64.b64decode(get("input/dictionary.txt",45000),validate=True)
        require(sha256(dictionary).hexdigest()==DICT_SHA,"immutable no-row template")
        value=report(get("input/left.csv",8192),get("input/right.csv",8192),dictionary)
    out=json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)
    require(len(out.encode())<4000,"complete workbook envelope exceeds stdout cap")
    print(out)


if __name__=="__main__":
    main()
