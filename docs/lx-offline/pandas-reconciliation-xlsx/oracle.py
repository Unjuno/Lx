"""Lossless XLSX recovery and typed verification with stdlib OOXML, not openpyxl."""
from base64 import b64decode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile,ZIP_STORED
import zlib
import join_oracle

D=Path(__file__).resolve().parent
PIN="d4033d455f5007059c9b783f060a8946ffcece5f2d4713809e886090ca02787d"
NS="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL="{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
MEMBERS={"docProps/app.xml","docProps/core.xml","xl/theme/theme1.xml","xl/worksheets/sheet1.xml",
         "xl/styles.xml","_rels/.rels","xl/workbook.xml","xl/_rels/workbook.xml.rels","[Content_Types].xml"}


def need(ok,why):
    if not ok:
        raise ValueError(why)


def recover(envelope,dictionary):
    keys={"schema","codec","sheet","source_sha256","dictionary_sha256","xlsx_bytes","xlsx_sha256",
          "payload","rows","pandas","writer"}
    need(type(envelope) is dict and set(envelope)==keys and envelope["schema"]=="LX-XLSX-v1"
         and envelope["codec"]=="zlib+dictionary+base64" and envelope["sheet"]=="Reconciled",
         "strict result envelope")
    need(envelope["writer"]=="3.1.5" and type(envelope["pandas"]) is str,"version fields")
    need(sha256(dictionary).hexdigest()==PIN and envelope["dictionary_sha256"]==PIN,"static dictionary identity")
    n=envelope["xlsx_bytes"]
    need(type(n) is int and 0<n<=40000 and type(envelope["payload"]) is str
         and 0<len(envelope["payload"])<=3600,"payload bounds")
    c=zlib.decompressobj(zdict=dictionary)
    raw=c.decompress(b64decode(envelope["payload"],validate=True),n+1)
    need(len(raw)==n and c.eof and not c.unused_data and not c.unconsumed_tail,"exact compressed stream")
    need(sha256(raw).hexdigest()==envelope["xlsx_sha256"],"workbook SHA-256")
    return raw


def parse(raw):
    with ZipFile(BytesIO(raw)) as z:
        items=z.infolist()
        need(len(items)==len(MEMBERS) and set(z.namelist())==MEMBERS and z.testzip() is None and
             all(i.compress_type==ZIP_STORED and not (i.flag_bits&1) for i in items),"plain typed workbook ZIP")
        for name in ("_rels/.rels","xl/_rels/workbook.xml.rels"):
            tree=ET.fromstring(z.read(name))
            need(all(r.get("TargetMode","Internal")=="Internal" for r in tree),"external relationship")
            if name.endswith("workbook.xml.rels"):
                by_id={r.get("Id"):r.get("Target") for r in tree}
                need(by_id=={"rId1":"/xl/worksheets/sheet1.xml","rId2":"styles.xml","rId3":"theme/theme1.xml"},
                     "exact worksheet relation")
        book=ET.fromstring(z.read("xl/workbook.xml"))
        sheets=book.findall(NS+"sheets/"+NS+"sheet")
        need(len(sheets)==1 and sheets[0].get("name")=="Reconciled" and sheets[0].get(REL+"id")=="rId1",
             "single named sheet")
        sheet=ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    need(not sheet.findall(".//"+NS+"f") and not sheet.findall(".//"+NS+"hyperlink"),"data only XML")
    cells={}
    for i,row in enumerate(sheet.findall(NS+"sheetData/"+NS+"row"),1):
        need(row.get("r")==str(i),"row order")
        for c in row:
            ref=c.get("r")
            m=re.fullmatch(r"([A-K])([1-9][0-9]?)",str(ref))
            need(m is not None and int(m[2])==i and ref not in cells,"cell address")
            t=c.get("t")
            if t=="inlineStr":
                value=c.find(NS+"is/"+NS+"t")
                need(value is not None and value.text is not None,"native text")
                cells[ref]=value.text
            else:
                value=c.find(NS+"v")
                need(value is not None and type(value.text) is str,"native cell value")
                if t=="b":
                    need(value.text in ("0","1"),"native boolean")
                    cells[ref]=value.text=="1"
                else:
                    need(t=="n" and re.fullmatch(r"-?[0-9]+",value.text) is not None,"native integer")
                    cells[ref]=int(value.text)
    return cells


def audit(envelope,left,right,dictionary):
    want=join_oracle.expected(left,right)
    need(type(envelope["rows"]) is int and envelope["rows"]==len(want["rows"]) and
         envelope["source_sha256"]==[sha256(v).hexdigest() for v in (left,right)],"CSV input binding")
    raw=recover(envelope,dictionary)
    cells=parse(raw)
    intended={chr(65+c)+str(r):v for r,row in enumerate([want["columns"],*want["rows"]],1)
              for c,v in enumerate(row) if v is not None}
    need(set(cells)==set(intended),"typed populated/blank coordinates")
    need(all(type(cells[k]) is type(v) and cells[k]==v for k,v in intended.items()),"typed values")
    data_rows=want["rows"]
    return dict(workbook_rows=len(data_rows),populated_cells=len(cells),
                blank_cells=11*(len(data_rows)+1)-len(cells),
                integer_cells=sum(type(x) is int for x in cells.values()),
                numeric_zero_cells=sum(type(x) is int and x==0 for x in cells.values()),
                boolean_cells=sum(type(x) is bool for x in cells.values()),
                false_cells=sum(x is False for x in cells.values()),
                timestamp_text_cells=sum(type(cells.get("A"+str(r))) is str for r in range(2,len(data_rows)+2)),
                value_conflicts=want["counts"]["value"]["conflict"],
                quality_conflicts=want["counts"]["verified"]["conflict"],xlsx_sha256=sha256(raw).hexdigest())


def dictionary(path):
    return b64decode(path.read_bytes(),validate=True)


if __name__=="__main__":
    # Stdout receipt is piped in; optional arguments allow independent readback of custom inputs.
    inputs=list(map(Path,sys.argv[1:])) or [D/n for n in ("left.csv","right.csv","dictionary.txt")]
    if len(inputs) not in (3,4):
        raise ValueError("supply LEFT.csv RIGHT.csv DICTIONARY.txt [NEW.xlsx]")
    e=json.load(sys.stdin)
    d=dictionary(inputs[2])
    summary=audit(e,inputs[0].read_bytes(),inputs[1].read_bytes(),d)
    if len(inputs)==4:
        with inputs[3].open("xb") as f:
            f.write(recover(e,d))
    print(json.dumps(summary,sort_keys=True))
