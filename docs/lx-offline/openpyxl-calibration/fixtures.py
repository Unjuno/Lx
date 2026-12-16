"""Independently generate two real data-only OOXML workbooks, no openpyxl."""
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
P = "http://schemas.openxmlformats.org/package/2006/relationships"
T = "http://schemas.openxmlformats.org/package/2006/content-types"
CASE_A = [(0,2),(1,1),(2,6),(3,6),(4,11),(5,10)]
CASE_B = [(-2,-3.5),(-1,-4.5),(0,-2.5),(1,-2.5),(2,-2),(3,-1.5)]
HEADER = ["sensor", "reference", "reading", "include"]


def xml(tag, namespace, **attributes):
    return ET.Element(tag, xmlns=namespace, **attributes)


def make(rows, shared=False):
    """Make a narrow XLSX with typed numbers and booleans and either string storage."""
    sheet = xml("worksheet", S)
    grid = ET.SubElement(sheet, "sheetData")
    strings = []
    for i, values in enumerate([HEADER, *rows], 1):
        row = ET.SubElement(grid, "row", r=str(i))
        for j, value in enumerate(values):
            cell = ET.SubElement(row, "c", r="ABCD"[j]+str(i))
            if type(value) is str:
                if shared:
                    if value not in strings:
                        strings.append(value)
                    cell.set("t", "s")
                    ET.SubElement(cell, "v").text = str(strings.index(value))
                else:
                    cell.set("t", "inlineStr")
                    ET.SubElement(ET.SubElement(cell, "is"), "t").text=value
            elif type(value) is bool:
                cell.set("t", "b")
                ET.SubElement(cell, "v").text = str(int(value))
            elif type(value) in (int, float):
                cell.set("t", "n")
                ET.SubElement(cell, "v").text = str(value)
            else:
                raise ValueError("unknown type")

    workbook = xml("workbook", S, **{"xmlns:r": R})
    sheets = ET.SubElement(workbook, "sheets")
    ET.SubElement(sheets, "sheet", name="Measurements", sheetId="1", **{"r:id": "rId1"})
    rootrels = xml("Relationships", P)
    ET.SubElement(rootrels, "Relationship", Id="rId1", Type=R+"/officeDocument", Target="xl/workbook.xml")
    workrels = xml("Relationships", P)
    ET.SubElement(workrels, "Relationship", Id="rId1", Type=R+"/worksheet", Target="worksheets/sheet1.xml")
    content = xml("Types", T)
    ET.SubElement(content, "Default", Extension="rels", ContentType=P+"+xml")
    # The relationship content type's canonical MIME string differs from the namespace.
    content[0].set("ContentType", "application/vnd.openxmlformats-package.relationships+xml")
    ET.SubElement(content, "Default", Extension="xml", ContentType="application/xml")
    parts = {"[Content_Types].xml":content, "_rels/.rels":rootrels,
             "xl/workbook.xml":workbook, "xl/_rels/workbook.xml.rels":workrels,
             "xl/worksheets/sheet1.xml":sheet}
    for suffix, spec in (("workbook.xml", "sheet.main"), ("worksheets/sheet1.xml", "worksheet")):
        ET.SubElement(content,"Override",PartName="/xl/"+suffix,
                      ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml."+spec+"+xml")
    if shared:
        shared_text = xml("sst", S, uniqueCount=str(len(strings)))
        for string in strings:
            ET.SubElement(ET.SubElement(shared_text,"si"),"t").text = string
        parts["xl/sharedStrings.xml"]=shared_text
        ET.SubElement(workrels, "Relationship", Id="rId2", Type=R+"/sharedStrings", Target="sharedStrings.xml")
        ET.SubElement(content, "Override", PartName="/xl/sharedStrings.xml",
                      ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml")
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        for name, root in sorted(parts.items()):
            entry = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100444 << 16
            z.writestr(entry, ET.tostring(root, encoding="utf-8"), ZIP_DEFLATED, 9)
    return buf.getvalue()


def books():
    for j, extra in enumerate((("A",8,1000,False),("B",6,-1000,False))):
        rows = [(key,x,y,True) for key, values in (("A",CASE_A),("B",CASE_B)) for x,y in values[j*3:j*3+3]]
        yield f"run-{j+1}.xlsx", make([*rows, extra], shared=bool(j))


if __name__ == "__main__":
    for name, payload in books():
        with Path(name).open("xb") as stream:
            stream.write(payload)
