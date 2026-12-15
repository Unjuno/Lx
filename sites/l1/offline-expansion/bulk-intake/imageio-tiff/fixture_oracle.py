"""Independent verifier for the single-strip, unsigned, little-endian TIFF fixture."""
import hashlib
import struct

PIXELS = (0,1,255,256,1024,2047,4095,8192,16383,32767,
          32768,43690,43981,49152,57343,60001,65400,65533,65534,65535)
PIXEL_BYTES = struct.pack("<20H", *PIXELS)


def check_plain_tiff(data):
    if not 8 <= len(data) <= 8192 or data[:4] != b"II*\x00":
        raise ValueError("not a bounded little-endian classic TIFF")
    ifd = struct.unpack_from("<I", data, 4)[0]
    if not 8 <= ifd <= len(data)-2:
        raise ValueError("invalid directory placement")
    count = struct.unpack_from("<H", data, ifd)[0]
    end = ifd+2+12*count
    if not 1 <= count <= 40 or end+4 > len(data) or struct.unpack_from("<I", data, end)[0] != 0:
        raise ValueError("expected exactly one bounded TIFF directory")
    required = {256:5,257:4,258:16,259:1,262:1,277:1,278:4,279:40}
    interesting = set(required) | {273,339}
    values = {}
    for offset in range(ifd+2,end,12):
        tag,kind,number = struct.unpack_from("<HHI",data,offset)
        if tag in {322,323,324,325,330}:
            raise ValueError("tile or nested TIFF not in fixture")
        if tag in interesting:
            if tag in values or number != 1 or kind not in {3,4}:
                raise ValueError("invalid scalar TIFF tag")
            values[tag] = struct.unpack_from("<H" if kind==3 else "<I",data,offset+8)[0]
    if any(values.get(k) != v for k,v in required.items()) or values.get(339,1) != 1:
        raise ValueError("unexpected uncompressed uint16 layout")
    payload = values.get(273,0)
    if not 8 <= payload <= len(data)-40 or data[payload:payload+40] != PIXEL_BYTES:
        raise ValueError("exact packed fixture pixels not present")
    return {"pixel_sha256":hashlib.sha256(data[payload:payload+40]).hexdigest(),
            "payload_offset":payload, "compression":values[259]}
