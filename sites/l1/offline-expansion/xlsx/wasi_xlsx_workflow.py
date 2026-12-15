"""Read a bounded legacy scalar XLSX and emit a typed scientific XLSX in memory."""
import base64
import hashlib
import io
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile

import openpyxl
from openpyxl import load_workbook

MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
DOC_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
PARTS = frozenset({
    "[Content_Types].xml", "_rels/.rels", "docProps/app.xml", "docProps/core.xml",
    "xl/_rels/workbook.xml.rels", "xl/styles.xml", "xl/theme/theme1.xml",
    "xl/workbook.xml", "xl/worksheets/sheet1.xml",
})
MAX_INPUT = 8192
MAX_EXPANDED = 32768
MAX_VALUE = 10**8


def require(ok, why):
    if not ok:
        raise ValueError(why)


def _inspect_book(raw):
    require(isinstance(raw, bytes) and 0 < len(raw) <= MAX_INPUT, "xlsx size")
    with ZipFile(io.BytesIO(raw)) as z:
        entries = z.infolist()
        require(len(entries) == len(PARTS) and {i.filename for i in entries} == PARTS,
                "unsupported workbook parts")
        require(sum(i.file_size for i in entries) <= MAX_EXPANDED
                and all(i.compress_type in (ZIP_STORED, ZIP_DEFLATED)
                        and not i.flag_bits & 1 for i in entries), "unsupported archive encoding")
        nodes = {}
        for i in entries:
            with z.open(i) as f:
                part = f.read(i.file_size + 1)
            require(len(part) == i.file_size and "<!" not in part.decode("utf-8"),
                    "unsafe XML declaration")
            nodes[i.filename] = ET.fromstring(part)
    rel = nodes["xl/_rels/workbook.xml.rels"]
    ws = [r for r in rel if r.get("Type") == DOC_REL + "/worksheet"]
    require(len(ws) == 1 and ws[0].get("Target") in ("worksheets/sheet1.xml", "/xl/worksheets/sheet1.xml"),
            "worksheet relationship")
    for name in ("_rels/.rels", "xl/_rels/workbook.xml.rels"):
        records = nodes[name]
        require(all(r.get("TargetMode") in (None, "Internal") for r in records),
                "external relationship")
        require(records.tag == f"{{{PKG_REL}}}Relationships" and len(records) == 3
                and len({r.get("Id") for r in records}) == len(records)
                and all(r.tag == f"{{{PKG_REL}}}Relationship" for r in records), "relationship structure")
    book = nodes["xl/workbook.xml"]
    sheet_collections = book.findall(f"{{{MAIN}}}sheets")
    require(len(sheet_collections) == 1 and len(sheet_collections[0]) == 1, "one sheet collection")
    sheets = sheet_collections[0].findall(f"{{{MAIN}}}sheet")
    require(len(sheets) == 1 and sheets[0].get("name") == "Sheet"
            and sheets[0].get(f"{{{DOC_REL}}}id") == ws[0].get("Id"), "legacy sheet identity")
    sheet = nodes["xl/worksheets/sheet1.xml"]
    require(sheet.tag == f"{{{MAIN}}}worksheet"
            and all(n.tag.rsplit("}", 1)[-1] in (
                "sheetPr", "dimension", "sheetViews", "sheetFormatPr", "sheetData", "pageMargins",
            ) for n in sheet), "unsupported worksheet metadata")
    blocks = sheet.findall(f"{{{MAIN}}}sheetData")
    require(len(blocks) == 1, "exactly one worksheet data block")
    require(len({child.tag for child in sheet}) == len(sheet), "duplicate worksheet metadata")
    rows = list(blocks[0])
    require(len(rows) == 1 and rows[0].tag == f"{{{MAIN}}}row" and rows[0].get("r") == "1",
            "expected two legacy cells")
    cells = list(rows[0])
    require(len(cells) == 2 and all(c.tag == f"{{{MAIN}}}c" and set(c.attrib) <= {"r", "t"}
                                    for c in cells), "unexpected or styled cells")
    a, b = cells
    require(a.get("r") == "A1" and a.get("t") == "inlineStr"
            and b.get("r") == "B1" and b.get("t") in (None, "n"), "cell type")
    require([n.tag for n in a] == [f"{{{MAIN}}}is"]
            and [n.tag for n in a[0]] == [f"{{{MAIN}}}t"] and not list(a[0][0])
            and [n.tag for n in b] == [f"{{{MAIN}}}v"] and not list(b[0]), "formula or rich text unsupported")


def _source_cells(raw):
    try:
        _inspect_book(raw)
        workbook = load_workbook(io.BytesIO(raw), read_only=True, data_only=False, keep_links=False)
        try:
            left, right = next(workbook["Sheet"].iter_rows(
                min_row=1, max_row=1, min_col=1, max_col=2, values_only=True,
            ))
        finally:
            workbook.close()
    except (BadZipFile, ET.ParseError, KeyError, EOFError, OSError, RuntimeError, StopIteration) as exc:
        raise ValueError("invalid legacy workbook") from exc
    require(isinstance(left, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,31}", left)
            and type(right) is int and abs(right) <= MAX_VALUE, "unsupported legacy scalar values")
    return left, right


def _samples(raw):
    require(isinstance(raw, bytes) and 0 < len(raw) <= 2048, "sample size")
    def object_pairs(pairs):
        require(len(pairs) == 1 and pairs[0][0] == "x", "exactly one x field")
        return dict(pairs)
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=object_pairs)
    require(isinstance(data, dict), "sample object")
    values = data["x"]
    require(isinstance(values, list) and 1 <= len(values) <= 64
            and all(type(x) is int and abs(x) <= MAX_VALUE for x in values), "bounded integer samples")
    return values


def _sheet(rows):
    rendered = []
    for index, row in enumerate(rows, 1):
        fields = []
        for col, value in zip("AB", row, strict=True):
            cell = f"{col}{index}"
            if type(value) is int:
                fields.append(f'<c r="{cell}" t="n"><v>{value}</v></c>')
            else:
                # All labels are fixed, or matched by the safe ASCII scalar grammar.
                fields.append(f'<c r="{cell}" t="inlineStr"><is><t xml:space="preserve">{value}</t></is></c>')
        rendered.append(f'<row r="{index}">{"".join(fields)}</row>')
    return f'<worksheet xmlns="{MAIN}"><sheetData>{"".join(rendered)}</sheetData></worksheet>'


def _output_sheet(parts):
    out = io.BytesIO()
    with ZipFile(out, "w", compression=ZIP_STORED) as z:
        from zipfile import ZipInfo
        for name, source in parts.items():
            z.writestr(ZipInfo(name), source)
    return out.getvalue()


def run_workflow(xlsx, source):
    cells = _source_cells(xlsx)
    x = _samples(source)
    book = "application/vnd.openxmlformats-officedocument.spreadsheetml."
    return _output_sheet({
        "[Content_Types].xml": f'<Types xmlns="{CT}">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            f'<Override PartName="/xl/workbook.xml" ContentType="{book}sheet.main+xml"/>'
            f'<Override PartName="/xl/worksheets/sheet1.xml" ContentType="{book}worksheet+xml"/>'
            f'<Override PartName="/xl/worksheets/sheet2.xml" ContentType="{book}worksheet+xml"/></Types>',
        "_rels/.rels": f'<Relationships xmlns="{PKG_REL}"><Relationship Id="rId1" '
            f'Type="{DOC_REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": f'<workbook xmlns="{MAIN}" xmlns:r="{DOC_REL}"><sheets>'
            '<sheet name="Sheet" sheetId="1" r:id="rId1"/><sheet name="Results" sheetId="2" r:id="rId2"/>'
            '</sheets></workbook>',
        "xl/_rels/workbook.xml.rels": f'<Relationships xmlns="{PKG_REL}">'
            f'<Relationship Id="rId1" Type="{DOC_REL}/worksheet" Target="worksheets/sheet1.xml"/>'
            f'<Relationship Id="rId2" Type="{DOC_REL}/worksheet" Target="worksheets/sheet2.xml"/></Relationships>',
        "xl/worksheets/sheet1.xml": _sheet([cells]),
        "xl/worksheets/sheet2.xml": _sheet([("sum", sum(x)), ("x", "d_sum_squares"), *((t, 2*t) for t in x)]),
    })


def main():
    import sys
    import zlib
    from importlib.metadata import version
    require(sys.platform == "wasi" and "/python315.zip/" in openpyxl.__file__
            and openpyxl.__version__ == "3.1.5" and version("et-xmlfile") == "2.0.0", "wrong archived runtime")
    source = Path("/work").joinpath("legacy-sheet.xlsx.b64").read_bytes().strip()
    raw = base64.b64decode(source, validate=True)
    out = run_workflow(raw, Path("/work").joinpath("legacy-samples.json").read_bytes())
    envelope = json.dumps({
        "raw_bytes": len(out), "sha256": hashlib.sha256(out).hexdigest(),
        "xlsx_zlib_b64": base64.b64encode(zlib.compress(out, 9)).decode("ascii"),
        "openpyxl": openpyxl.__version__,
    }, sort_keys=True, separators=(",", ":"))
    require(len(envelope.encode("ascii")) + 1 < 4000, "recovery envelope exceeds stdout")
    print(envelope)


if __name__ == "__main__":
    main()
