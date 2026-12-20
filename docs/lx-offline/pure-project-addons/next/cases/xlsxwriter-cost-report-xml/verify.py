"""Independently check raw XLSX or two complete worksheet parts, using only stdlib."""
import argparse
import hashlib
import io
import json
import pathlib
import re
import stat
import sys
import xml.etree.ElementTree as ET
import zipfile

N = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
SS = "xl/sharedStrings.xml"
SHEET = "xl/worksheets/sheet1.xml"
REQUIRED = {
    SS,SHEET,"[Content_Types].xml","_rels/.rels","xl/_rels/workbook.xml.rels",
    "xl/workbook.xml","xl/styles.xml","xl/theme/theme1.xml","docProps/core.xml","docProps/app.xml"
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def unique(items):
    out = {}
    for k,v in items:
        require(k not in out,"duplicate JSON key")
        out[k]=v
    return out


def json_data(raw):
    def bad(_):
        raise ValueError("non-finite JSON")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=bad)


def fixture_rows(raw):
    require(0<len(raw)<=4096,"fixture byte limit")
    data=json_data(raw)
    require(type(data) is dict and set(data)=={"items"} and type(data["items"]) is list
            and 1<=len(data["items"])<=48,"fixture schema")
    rows=[]
    for r in data["items"]:
        require(type(r) is dict and set(r)=={"item","units","unit_price_cents"},"item keys")
        name,units,cents=[r[x] for x in ("item","units","unit_price_cents")]
        require(type(name) is str and name.strip() and len(name.encode())<=64,"item name")
        require(all(type(x) is int and 0<=x<=1_000_000 for x in (units,cents)),"item integers")
        rows.append((name,units,cents))
    return rows


def xml_part(raw):
    require(0<len(raw)<=65536 and b"<!" not in raw,"unexpected XML declaration or size")
    return ET.fromstring(raw)


def parts(fixture,sheet,strings):
    rows=fixture_rows(fixture)
    x=xml_part(sheet)
    s=xml_part(strings)
    require(x.tag==N+"worksheet" and s.tag==N+"sst","worksheet formats")
    require(not any(x.find(N+name) is not None for name in ("hyperlinks","drawing","legacyDrawing")),
            "unexpected active or linked worksheet feature")
    labels=[]
    for item in s:
        require(item.tag==N+"si" and len(item)==1 and item[0].tag==N+"t",
                "expected plain shared string")
        labels.append(item[0].text or "")
    cells={}
    for cell in x.findall(f"{N}sheetData/{N}row/{N}c"):
        key=cell.get("r")
        require(key and re.fullmatch(r"[A-D][1-9][0-9]?",key) and key not in cells,
                "unexpected cell address or duplicate")
        v=cell.findtext(N+"v")
        require(type(v) is str and re.fullmatch(r"0|[1-9][0-9]{0,13}",v) is not None,
                "invalid cell value")
        formula=cell.findtext(N+"f")
        dtype=cell.get("t","n")
        require(len(cell)==(1 if formula is None else 2) and dtype in ("n","s"),
                "unexpected cell contents")
        if dtype=="s":
            require(formula is None and int(v)<len(labels),"invalid text cell")
            cells[key]=(labels[int(v)],None)
        else:
            cells[key]=(int(v),formula)
    expected={f"{col}1":(label,None) for col,label in zip("ABCD",
        ("Item","Units","Unit price (cents)","Line total (cents)"),strict=True)}
    total=0
    for i,(label,units,cents) in enumerate(rows,2):
        expected[f"A{i}"]=(label,None)
        expected[f"B{i}"]=(units,None)
        expected[f"C{i}"]=(cents,None)
        value=units*cents
        expected[f"D{i}"]=(value,f"B{i}*C{i}")
        total+=value
    end=len(rows)+1
    expected[f"A{end+1}"]=("Total",None)
    expected[f"D{end+1}"]=(total,f"SUM(D2:D{end})")
    require(cells==expected,"unexpected report values or formulas")
    return {"rows":len(rows),"cells":len(cells),"formulas":len(rows)+1,"total_cents":total}


def verify_xlsx(fixture,raw):
    require(0<len(raw)<=32768 and raw.startswith(b"PK\x03\x04"),"XLSX raw size or magic")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos=archive.infolist()
        require(len(infos)==len(REQUIRED) and {i.filename for i in infos}==REQUIRED,
                "unexpected workbook members")
        require(all(not i.is_dir() and not(i.flag_bits&1) and
                    stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG) and
                    i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)
                    for i in infos) and sum(i.file_size for i in infos)<=65536,
                "unexpected workbook member bounds")
        require(archive.testzip() is None,"bad workbook CRC")
        sheet,strings=(archive.read(n) for n in (SHEET,SS))
        workbook=xml_part(archive.read("xl/workbook.xml"))
        names=[k.get("name") for k in workbook.findall(f"{N}sheets/{N}sheet")]
        require(names==["Report"],"unexpected sheet catalog")
        for name in ("_rels/.rels","xl/_rels/workbook.xml.rels"):
            require(all(item.get("TargetMode") in (None,"Internal")
                        for item in xml_part(archive.read(name))),
                    "external workbook relationship")
    return parts(fixture,sheet,strings) | {"complete_xlsx_readback":True,
        "xlsx_sha256":hashlib.sha256(raw).hexdigest(),"xlsx_bytes":len(raw)}


def verify_excerpt(fixture,doc,require_wasi=False):
    expected={"schema","version","platform","python","input_sha256",
              "xlsx_bytes","xlsx_sha256","binary_output","sheet_xml","strings_xml"}
    require(type(doc) is dict and set(doc)==expected and
            doc["schema"]=="lx.xlsxwriter-cost-report/v1" and doc["version"]=="3.3.5" and
            doc["binary_output"] is False and doc["input_sha256"]==hashlib.sha256(fixture).hexdigest(),
            "invalid XML proof record")
    require(type(doc["xlsx_bytes"]) is int and 0<doc["xlsx_bytes"]<=32768 and
            type(doc["xlsx_sha256"]) is str and re.fullmatch(r"[0-9a-f]{64}",doc["xlsx_sha256"]),
            "invalid workbook metadata")
    if require_wasi:
        require((doc["platform"],doc["python"])==("wasi","3.15.2"),"not a WASI runtime marker")
    require(all(type(doc[k]) is str and 0<len(doc[k].encode())<4000
                for k in ("sheet_xml","strings_xml")),"invalid XML part type or bounds")
    return parts(fixture,doc["sheet_xml"].encode(),doc["strings_xml"].encode()) | {
        "complete_xlsx_readback":False,"declared_xlsx_sha256":doc["xlsx_sha256"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("fixture",type=pathlib.Path)
    p.add_argument("--xlsx",action="store_true",help="verify full binary workbook from stdin")
    p.add_argument("--require-wasi",action="store_true",help="require the WASI marker in XML-only stdout")
    a=p.parse_args()
    try:
        with a.fixture.open("rb") as f: source=f.read(4097)
        raw=sys.stdin.buffer.read(32769 if a.xlsx else 4000)
        if a.xlsx:
            found=verify_xlsx(source,raw)
        else:
            require(0<len(raw)<4000 and raw.endswith(b"\n"),"stdout bytes invalid")
            found=verify_excerpt(source,json_data(raw),a.require_wasi)
        print(json.dumps(found,sort_keys=True,separators=(",",":")))
    except (OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile,ET.ParseError) as e:
        print(f"invalid saved workbook material: {e}",file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    try:
        raw=sys.stdin.buffer.read(4000)
        require(0<len(raw)<4000 and raw.endswith(b"\n"),"stdout bytes invalid")
        found=verify_excerpt(b'{"items":[{"item":"=2+2","units":4,"unit_price_cents":25},{"item":"Replacement","units":2,"unit_price_cents":175},{"item":"Cleanup","units":3,"unit_price_cents":80}]}\n',json_data(raw),True)
        print(json.dumps(found,sort_keys=True,separators=(",",":")))
    except (OSError,ValueError,TypeError,KeyError,ET.ParseError) as e:
        print(e,file=sys.stderr)
        sys.exit(2)
