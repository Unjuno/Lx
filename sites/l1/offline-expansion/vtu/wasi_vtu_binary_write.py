"""Write one validated little-endian inline-zlib VTU triangle mesh."""
import base64
import struct
import xml.etree.ElementTree as ET
import zlib

from wasi_vtu_mesh import MAX_BYTES, write_vtu

_BLOCK=32768


def _inline(data):
    chunks=[zlib.compress(data[i:i+_BLOCK]) for i in range(0,len(data),_BLOCK)]
    last=len(data)-_BLOCK*(len(chunks)-1)
    fields=[len(chunks),_BLOCK,last,*map(len,chunks)]
    header=struct.pack(f"<{len(fields)}I",*fields)
    return (base64.b64encode(header)+base64.b64encode(b"".join(chunks))).decode("ascii")


def write_vtu_binary(mesh):
    """Return the bounded meshio 5.3.5-default-compatible compressed profile.

    Existing ASCII model validation stays authoritative. This does not write
    to disk or promise a general meshio file, multi-Piece XML, or a transport.
    """
    canonical=write_vtu(mesh)
    # Decoder normalizes wire values to the same bounded ASCII representation.
    # The canonical ASCII writer omits the single optional coordinate name.
    if len(canonical)+len(b' Name="Points"')>MAX_BYTES:
        raise ValueError("normalized VTU byte limit")
    root=ET.fromstring(canonical)
    root.set("compressor","vtkZLibDataCompressor")
    points=root.find("UnstructuredGrid/Piece/Points/DataArray")
    points.set("Name","Points")
    for node in root.iter("DataArray"):
        tokens=node.text.split()
        if node.get("type")=="Float64":
            values=list(map(float,tokens))
            code="d"
        else:
            # Connectivity, offsets, and VTK cell ids follow legacy x86 Int64.
            values=list(map(int,tokens))
            node.set("type","Int64")
            code="q"
        node.text=_inline(struct.pack(f"<{len(values)}{code}",*values))
        node.set("format","binary")
    out=ET.tostring(root,encoding="ascii")
    if len(out)>MAX_BYTES:
        raise ValueError("compressed VTU byte limit")
    return out
