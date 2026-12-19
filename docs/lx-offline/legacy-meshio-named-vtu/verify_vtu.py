"""Verify the local repo-generated, fixed legacy VTU; not a parser for untrusted XML."""
import base64
import hashlib
import json
import struct
import sys
import xml.etree.ElementTree as ET
import zlib

def verify(data):
    if len(data) >= 4096 or b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
        raise ValueError("unexpected VTU byte envelope")
    root = ET.fromstring(data)
    if root.tag != "VTKFile" or any(root.get(k) != v for k,v in {
        "type":"UnstructuredGrid","byte_order":"LittleEndian","compressor":"vtkZLibDataCompressor"
    }.items()) or root.get("header_type","UInt32") != "UInt32":
        raise ValueError("unexpected VTU schema")
    piece, = root.findall("./UnstructuredGrid/Piece")
    if dict(piece.attrib) != {"NumberOfPoints":"3","NumberOfCells":"1"}:
        raise ValueError("unexpected entity dimensions")
    shapes={
      ("Points","Points"):(("Float64",),3,(0.,0.,0.,1.,0.,0.,0.,1.,0.)),
      ("Cells","connectivity"):(("Int32","Int64"),1,(0,1,2)),
      ("Cells","offsets"):(("Int32","Int64"),1,(3,)),
      ("Cells","types"):(("Int32","Int64"),1,(5,)),
      ("PointData","temperature"):(("Float64",),1,(1.,2.,3.)),
    }
    seen={}
    for section in piece:
      for element in section:
        key=section.tag,element.get("Name")
        typ=element.get("type")
        if key not in shapes or key in seen or element.tag!="DataArray": raise ValueError("unexpected array")
        allowed,n,vals=shapes[key]
        if typ not in allowed or element.get("format")!="binary" or int(element.get("NumberOfComponents","1"))!=n:
            raise ValueError("unexpected array specification")
        packing="<"+str(len(vals))+{"Float64":"d","Int32":"i","Int64":"q"}[typ]
        s=element.text.strip().encode("ascii")
        blocks, width, last, count=struct.unpack("<4I",base64.b64decode(s[:24],validate=True))
        chunk=base64.b64decode(s[24:],validate=True)
        if (blocks,width,last,count)!=(1,32768,struct.calcsize(packing),len(chunk)):
            raise ValueError("unexpected zlib frame")
        d=zlib.decompressobj()
        block=d.decompress(chunk,last+1)
        if len(block)!=last or not d.eof or d.unused_data or d.unconsumed_tail:
            raise ValueError("invalid bounded zlib output")
        unpacked=struct.unpack(packing,block)
        if unpacked!=vals: raise ValueError("old values differ")
        seen[key]=unpacked
    if seen.keys()!=shapes.keys(): raise ValueError("missing array")
    return {"arrays":len(seen),"scalars":sum(map(len,seen.values())),
            "points":3,"triangles":1,"field_sum":sum(seen[("PointData","temperature")]),
            "bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}

if __name__ == "__main__":
    print(json.dumps(verify(sys.stdin.buffer.read(4096)),sort_keys=True))
