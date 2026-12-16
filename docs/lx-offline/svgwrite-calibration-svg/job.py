"""Scientific calibration CSV -> genuine deterministic svgwrite 1.4.3 artifact."""
import csv
from io import StringIO
from xml.etree.ElementTree import Element,SubElement
import re,json,sys
from hashlib import sha256
from base64 import b64decode,b64encode
from zipfile import ZipFile
import svgwrite

HEADER=['id','setting_pct','bias_mv','u95_mv']
ID=re.compile("[A-Z][A-Z0-9]{0,5}")
NUMBER=re.compile(r"-?(?:0|[1-9][0-9]{0,2})")
NS="urn:lx:calibration:1"
def need(ok,reason):
    if not ok:raise ValueError(reason)

def integer(s,optional=False):
    if optional and not s:return None
    need(NUMBER.fullmatch(s),"noncanonical integer")
    return int(s)

def read(raw):
    need(0<len(raw)<=1024 and raw.endswith(b'\n') and not any(x in raw for x in (b"\r",b'"',b"'")),"bounded literal ASCII CSV")
    rows=list(csv.reader(StringIO(raw.decode('ascii')),strict=True))
    need(rows and rows[0]==HEADER and 1<=len(rows)-1<=8,"input header/count")
    got=[]; used=set()
    for row in rows[1:]:
        need(len(row)==4 and ID.fullmatch(row[0]) and row[0] not in used,"record id/width")
        name=row[0]; used.add(name)
        level=integer(row[1]); offset=integer(row[2],True); conf=integer(row[3],True)
        need(0<=level<=100 and (offset is None or abs(offset)<=40) and (conf is None or 0<=conf<=8),"out of plotted range")
        got.append((name,level,offset,conf))
    return got

def plot(raw):
    need(svgwrite.__version__=='1.4.3',"wrong upstream SVG writer")
    need(sys.platform!="wasi" or "python315.zip/svgwrite/__init__.py" in svgwrite.__file__,
         "unexpected svgwrite origin")
    rows=read(raw)
    pic=svgwrite.Drawing(size=(300,220),debug=False)
    pic.viewbox(0,0,300,220)
    pic.set_desc(title="Instrument calibration residuals",desc="Bias and 95% uncertainty; blank bias is omitted.")
    tag=lambda n:f"{{{NS}}}{n}"
    linked=Element(tag("dataset"),{"title":"calibration residuals","x_unit":"percent","y_unit":"millivolt",
        "uncertainty":"95 percent","rows":str(len(rows)),"sha256":sha256(raw).hexdigest()})
    pic.add(pic.line((36,100),(244,100),stroke="#75818a",id="zero"))
    pic.add(pic.line((38,198),(38,4),stroke="#243746",id="y-axis"))
    pic.add(pic.text("setting (%)",insert=(96,214),fill="#243746",font_size=12))
    pic.add(pic.text("bias (mV)",insert=(54,16),fill="#243746",font_size=12))
    for name,pct,bias,u in rows:
        SubElement(linked,tag("row"),dict(id=name,setting_pct=str(pct),
                   bias_mv="missing" if bias is None else str(bias),u95_mv="missing" if u is None else str(u)))
        if bias is None:continue
        x=38+2*pct;y=100-2*bias
        if u is not None:
            low=y-2*u; high=y+2*u
            path=f"M{x},{low} L{x},{high} M{x-4},{low} L{x+4},{low} M{x-4},{high} L{x+4},{high}"
            pic.add(pic.path(d=path,stroke="#255d6b",fill="none",id="u-"+name))
        fill="#296371" if u is not None else "white"
        pic.add(pic.circle(center=(x,y),r=3,fill=fill,stroke="#255d6b",id="point-"+name))
    pic.set_metadata(linked)
    svg=pic.tostring().encode('utf-8')
    pack=dict(source_sha256=sha256(raw).hexdigest(),svg_sha256=sha256(svg).hexdigest(),svg_base64=b64encode(svg).decode('ascii'))
    line=json.dumps(pack,sort_keys=True,separators=(",",":"))
    need(len(line.encode('ascii'))+1<=4000,"ordinary output envelope")
    return pack

def run(path):
    with ZipFile(path) as z,z.open("source.txt") as f:
        raw=b64decode(f.read(1368),validate=True);need(not f.read(1),"source envelope")
    print(json.dumps(plot(raw),sort_keys=True,separators=(",",":")))
if __name__=="__main__":run("/work/project.zip")
