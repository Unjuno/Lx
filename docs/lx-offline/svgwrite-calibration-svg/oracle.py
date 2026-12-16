"""Independently derive SVG mark coordinates and decode metadata."""
from base64 import b64decode
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json,re,sys
import xml.etree.ElementTree as ET
S="{http://www.w3.org/2000/svg}"; L="{urn:lx:calibration:1}"

def verify(raw,v):
    source=raw.decode('ascii').splitlines()
    assert source[0]=="id,setting_pct,bias_mv,u95_mv"
    expected={}
    for rec in source[1:]:
        id_,x,y,u=rec.split(',')
        expected[id_]=(int(x),int(y) if y else None,int(u) if u else None)
    svg=b64decode(v["svg_base64"],validate=True)
    assert v["source_sha256"]==sha256(raw).hexdigest() and v["svg_sha256"]==sha256(svg).hexdigest()
    xml=ET.fromstring(svg)
    assert xml.tag==S+"svg" and xml.attrib["viewBox"]=="0,0,300,220"
    assert (xml.attrib["width"],xml.attrib["height"])==("300","220")
    assert all(e.tag in {S+x for x in ('svg','title','desc','metadata','defs','line','text','path','circle')}|{L+'dataset',L+'row'} for e in xml.iter())
    data=xml.find(S+'metadata').find(L+'dataset')
    assert data.attrib==dict(title="calibration residuals",x_unit="percent",y_unit="millivolt",
                             uncertainty="95 percent",rows=str(len(expected)),sha256=sha256(raw).hexdigest())
    entries=list(data); assert len(entries)==len(expected)
    assert [e.attrib['id'] for e in entries]==list(expected)
    assert all(e.tag==L+'row' and len(e.attrib)==4 for e in entries)
    geo={(e.tag,e.attrib.get("id")):e.attrib for e in list(xml) if e.tag in {S+'circle',S+'path'}}
    assert len(geo)==sum(e.tag in {S+"circle",S+"path"} for e in list(xml))
    for elm in entries:
        key=elm.attrib['id']; p,b,c=expected[key]
        for name,num in dict(setting_pct=p,bias_mv=b,u95_mv=c).items():
            assert elm.attrib[name]==("missing" if num is None else str(num))
        circle=geo.pop((S+'circle','point-'+key),None)
        interval=geo.pop((S+'path','u-'+key),None)
        if b is None:
            assert circle is interval is None
            continue
        # Domain [0,100] spans [38,238]; y-axis positive physical direction is upward.
        assert (Fraction(circle['cx'])-38)/200==Fraction(p,100)
        assert (100-Fraction(circle['cy']))/2==b
        if c is None:
            assert interval is None and circle['fill']=="white"
        else:
            assert circle['fill']!="white"
            commands=re.findall(r"([ML])(-?\d+),(-?\d+)",interval['d'])
            assert "".join(k for k,_,_ in commands)=="MLMLML"
            px=Fraction(circle['cx']); py=Fraction(circle['cy'])
            p2=[(Fraction(x),Fraction(y)) for _,x,y in commands]
            assert p2[0][0]==p2[1][0]==px
            assert p2[1][1]-p2[0][1]==4*c and p2[1][1]+p2[0][1]==2*py
            assert all(x1==px-4 and x2==px+4 and y1==y2==p2[j][1]
                       for j,((x1,y1),(x2,y2)) in enumerate(((p2[2],p2[3]),(p2[4],p2[5]))))
    assert not geo
    return dict(svg_sha256=sha256(svg).hexdigest(),svg_bytes=len(svg),metadata_rows=len(expected),
                point_count=sum(b is not None for _,b,_ in expected.values()),
                confidence_paths=sum(b is not None and c is not None for _,b,c in expected.values()),
                valid_zero_bias=[k for k,v in expected.items() if v[1]==0],
                missing_bias=[k for k,v in expected.items() if v[1] is None],
                missing_uncertainty=[k for k,v in expected.items() if v[1] is not None and v[2] is None])

if __name__=="__main__": print(json.dumps(verify(Path("fixture.csv").read_bytes(),json.load(sys.stdin)),sort_keys=True))
