"""Bounded ASCII VTU triangle exchange with explicit scalar point/cell fields.

No paths, network, binaries, compressed XML or implicit attribute dropping.
The input/output is bytes suitable for a separate named-artifact handoff.
This is one VTU subset, not the meshio API or generic XML ingestion.
"""
import base64
import hashlib
import json
import math
import re
import sys
import xml.etree.ElementTree as ET

MAX_BYTES=256*1024
MAX_POINTS=1024
MAX_CELLS=2048
MAX_FIELDS=4
_NAME=re.compile(r"[A-Za-z][A-Za-z0-9_]{0,31}")
_INT=re.compile(r"[+-]?[0-9]{1,9}")
_FLOAT=re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?")
_INTEGER_TYPES={"Int32","Int64","UInt8"}
SAMPLE={
    "points":[[0.,0.,0.],[2.,0.,0.],[2.,1.,0.],[0.,1.,0.]],
    "triangles":[[0,1,2],[0,2,3]],
    "point_data":{"temperature":[1.,2.,3.,4.]},
    "cell_data":{"pressure":[8.,13.]},
}
OLD_SAMPLE={
    "points":[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]],
    "triangles":[[0,1,2]],
    "point_data":{"temperature":[1.,2.,3.]},
    "cell_data":{},
}


def _real(value):
    if type(value) not in (int,float):
        raise ValueError("expected a finite real scalar")
    try:
        x=float(value)
    except OverflowError as error:
        raise ValueError("scalar outside Float64 range") from error
    if not math.isfinite(x):
        raise ValueError("scalar outside Float64 range")
    return x


def _normal(mesh):
    if type(mesh) is not dict or set(mesh)!={"points","triangles","point_data","cell_data"}:
        raise ValueError("expected exactly one triangle mesh with point and cell fields")
    def rows(key,limit,width,convert):
        items=mesh[key]
        if (not isinstance(items,(list,tuple)) or not 1<=len(items)<=limit
                or any(not isinstance(row,(list,tuple)) or len(row)!=width for row in items)):
            raise ValueError("invalid mesh dimensions")
        return [[convert(v) for v in row] for row in items]
    points=rows("points",MAX_POINTS,3,_real)
    def index(v):
        if type(v) is not int or not 0<=v<len(points):
            raise ValueError("triangle index out of range")
        return v
    triangles=rows("triangles",MAX_CELLS,3,index)
    if any(len(set(row))!=3 for row in triangles):
        raise ValueError("repeated index in triangle")
    def attrs(key,n):
        fs=mesh[key]
        if type(fs) is not dict or len(fs)>MAX_FIELDS:
            raise ValueError("invalid attribute count")
        out={}
        for name,values in fs.items():
            if not isinstance(name,str) or not _NAME.fullmatch(name):
                raise ValueError("invalid scalar attribute name")
            if not isinstance(values,(tuple,list)) or len(values)!=n:
                raise ValueError("wrong scalar attribute length")
            out[name]=[_real(v) for v in values]
        return out
    return {"points":points,"triangles":triangles,
            "point_data":attrs("point_data",len(points)),"cell_data":attrs("cell_data",len(triangles))}


def write_vtu(mesh):
    """Return standard ASCII VTU bytes for the supported mesh."""
    m=_normal(mesh)
    n,k=len(m["points"]),len(m["triangles"])
    root=ET.Element("VTKFile",type="UnstructuredGrid",version="0.1",byte_order="LittleEndian")
    piece=ET.SubElement(ET.SubElement(root,"UnstructuredGrid"),"Piece",
                        NumberOfPoints=str(n),NumberOfCells=str(k))
    def array(parent,kind,values,**attrs):
        node=ET.SubElement(parent,"DataArray",type=kind,format="ascii",**attrs)
        node.text=" ".join(map(str,values))
    pts=ET.SubElement(piece,"Points")
    array(pts,"Float64",(x for row in m["points"] for x in row),NumberOfComponents="3")
    cells=ET.SubElement(piece,"Cells")
    array(cells,"Int32",(i for row in m["triangles"] for i in row),Name="connectivity")
    array(cells,"Int32",range(3,3*k+1,3),Name="offsets")
    array(cells,"UInt8",[5]*k,Name="types")
    for tag,fields in (("PointData",m["point_data"]),("CellData",m["cell_data"])):
        parent=ET.SubElement(piece,tag)
        for key,values in sorted(fields.items()):
            array(parent,"Float64",values,Name=key)
    out=ET.tostring(root,encoding="ascii")
    if len(out)>MAX_BYTES:
        raise ValueError("VTU byte limit")
    return out


def _elements(node,allowed,required=()):
    if (node.text or "").strip():
        raise ValueError("unexpected text outside DataArray")
    result={}
    for child in node:
        if child.tag not in allowed or child.tag in result or (child.tail or "").strip():
            raise ValueError("unknown, duplicate or malformed element")
        result[child.tag]=child
    if any(k not in result for k in required):
        raise ValueError("missing required element")
    return result


def _array(node,types,count,components=1):
    if (node.tag!="DataArray" or len(node) or (node.tail or "").strip()
            or set(node.attrib)-{"Name","NumberOfComponents","type","format"}
            or node.get("format")!="ascii" or node.get("type") not in types
            or node.get("NumberOfComponents","1")!=str(components)):
        raise ValueError("unrecognized DataArray layout")
    tokens=(node.text or "").split()
    if len(tokens)!=count:
        raise ValueError("wrong DataArray length")
    if node.get("type") in _INTEGER_TYPES:
        if any(not _INT.fullmatch(v) for v in tokens):
            raise ValueError("invalid integer token")
        return list(map(int,tokens))
    if any(len(v)>32 or not _FLOAT.fullmatch(v) for v in tokens):
        raise ValueError("invalid Float64 token")
    return [_real(float(v)) for v in tokens]


def read_vtu(blob):
    """Recover everything in the supported ASCII VTU shape; reject other shapes."""
    if type(blob) is not bytes or not 1<=len(blob)<=MAX_BYTES:
        raise ValueError("invalid VTU byte length")
    if (not blob.isascii() or b"&" in blob or b"<!DOCTYPE" in blob.upper()
            or b"<!ENTITY" in blob.upper() or b"<![" in blob):
        raise ValueError("unsupported XML syntax")
    pi=blob.find(b"<?")
    if pi!=-1 and (pi!=0 or not blob.startswith(b"<?xml ") or blob.find(b"<?",2)!=-1):
        raise ValueError("unsupported processing instruction")
    try:
        root=ET.fromstring(blob)
    except (ET.ParseError,LookupError) as error:
        raise ValueError("invalid VTU XML") from error
    if (root.tag!="VTKFile" or root.get("type")!="UnstructuredGrid"
            or root.get("version")!="0.1" or root.get("byte_order") not in {"LittleEndian","BigEndian"}
            or set(root.attrib)!={"type","version","byte_order"}):
        raise ValueError("unsupported VTKFile header")
    grid=_elements(root,{"UnstructuredGrid"},{"UnstructuredGrid"})["UnstructuredGrid"]
    if grid.attrib:
        raise ValueError("unsupported grid metadata")
    p=_elements(grid,{"Piece"},{"Piece"})["Piece"]
    if set(p.attrib)!={"NumberOfPoints","NumberOfCells"}:
        raise ValueError("unsupported Piece metadata")
    def count(name,limit):
        s=p.get(name)
        if not _INT.fullmatch(s) or not 1<=int(s)<=limit:
            raise ValueError("invalid piece size")
        return int(s)
    n,k=count("NumberOfPoints",MAX_POINTS),count("NumberOfCells",MAX_CELLS)
    sub=_elements(p,{"Points","Cells","PointData","CellData"},{"Points","Cells"})
    if any(x.attrib for x in sub.values()):
        raise ValueError("unrepresented field metadata")
    pnode=_elements(sub["Points"],{"DataArray"},{"DataArray"})["DataArray"]
    coordinates=_array(pnode,{"Float64"},3*n,3)
    def arrays(node):
        if (node.text or "").strip():
            raise ValueError("unexpected text outside DataArray")
        out={}
        for child in node:
            name=child.get("Name")
            if not name or not _NAME.fullmatch(name) or name in out:
                raise ValueError("invalid or duplicate field name")
            out[name]=child
        return out
    ca=arrays(sub["Cells"])
    if set(ca)!={"connectivity","offsets","types"}:
        raise ValueError("invalid Cells arrays")
    conn=_array(ca["connectivity"],{"Int32","Int64"},3*k)
    if (_array(ca["offsets"],{"Int32","Int64"},k)!=list(range(3,3*k+1,3))
        or _array(ca["types"],_INTEGER_TYPES,k)!=[5]*k):
        raise ValueError("unsupported or inconsistent triangle cells")
    def fields(which,size):
        if which not in sub:
            return {}
        fa=arrays(sub[which])
        if len(fa)>MAX_FIELDS:
            raise ValueError("too many fields")
        return {name:_array(node,{"Float64"},size) for name,node in fa.items()}
    return _normal({"points":[coordinates[i:i+3] for i in range(0,3*n,3)],
                    "triangles":[conn[i:i+3] for i in range(0,3*k,3)],
                    "point_data":fields("PointData",n),"cell_data":fields("CellData",k)})


if __name__=="__main__":
    wire=write_vtu(SAMPLE)
    mesh=read_vtu(wire)
    assert mesh==SAMPLE and read_vtu(write_vtu(OLD_SAMPLE))==OLD_SAMPLE
    rejection=0
    for a,b in ((b">3 6<",b">3 3<"),(b">5 5<",b">5 8<"),
                (b">8.0 13.0<",b">8.0<"),(b"format=\"ascii\"",b"format=\"binary\""),
                (b"0 1 2 0 2 3",b"0 1 2 0 2 5")):
        assert a in wire
        try:
            read_vtu(wire.replace(a,b,1))
        except ValueError:
            rejection+=1
        else:
            raise AssertionError("invalid mesh accepted")
    out={"points":len(mesh["points"]),"triangles":len(mesh["triangles"]),
         "temperature_sum":sum(mesh["point_data"]["temperature"]),
         "pressure_sum":sum(mesh["cell_data"]["pressure"]),"rejected":rejection,
         "byte_length":len(wire),"sha256":hashlib.sha256(wire).hexdigest(),
         "vtu_b64":base64.b64encode(wire).decode("ascii")}
    sys.stdout.write(json.dumps(out,sort_keys=True,separators=(",",":")))
