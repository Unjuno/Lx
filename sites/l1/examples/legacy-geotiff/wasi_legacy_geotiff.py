"""One narrow classic GeoTIFF layout for the fixed legacy raster fixture."""
import hashlib
import json
import struct

SCALARS = {256: (4, 4), 257: (4, 4), 258: (3, 16), 259: (3, 1),
           262: (3, 1), 274: (3, 1), 277: (3, 1), 278: (4, 4),
           279: (4, 32), 284: (3, 1), 339: (3, 2)}
SCALE = (0.5, 0.5, 0.0)
TIE = (0.0, 0.0, 0.0, 10.0, 20.0, 0.0)
KEYS = (1, 1, 0, 3, 1024, 0, 1, 2, 1025, 0, 1, 1, 2048, 0, 1, 4326)
FORMATS = {3: "H", 4: "I", 12: "d"}
SPEC = {**{k: (t, 1) for k, (t, _) in SCALARS.items()},
        273: (4, 1), 33550: (12, 3), 33922: (12, 6), 34735: (3, len(KEYS))}


def encode_geotiff(pixels):
    if (not isinstance(pixels, (tuple, list)) or len(pixels) != 16 or
            any(type(v) is not int or not -32768 <= v <= 32767 for v in pixels)):
        raise ValueError("expected sixteen signed 16-bit samples")
    values = {**{k: (v,) for k, (_, v) in SCALARS.items()},
              33550: SCALE, 33922: TIE, 34735: KEYS}
    start = 8 + 2 + 12*len(SPEC) + 4
    strip = start + sum(struct.calcsize("<" + FORMATS[t]*n)
                        for t,n in SPEC.values()
                        if struct.calcsize("<" + FORMATS[t]*n) > 4)
    values[273] = (strip,)
    entries, payload = [], bytearray()
    for tag,(kind,count) in sorted(SPEC.items()):
        field = struct.pack("<"+FORMATS[kind]*count, *values[tag])
        if len(field) > 4:
            offset = start + len(payload)
            payload.extend(field)
            field = struct.pack("<I",offset)
        entries.append(struct.pack("<HHI",tag,kind,count)+field.ljust(4,b"\0"))
    return (b"II"+struct.pack("<HIH",42,8,len(SPEC))+b"".join(entries)+b"\0"*4
            +payload+struct.pack("<16h",*pixels))


def decode_geotiff(blob):
    if (type(blob) is not bytes or not 16 <= len(blob) <= 1024 or
            blob[:8] != b"II\x2a\x00\x08\x00\x00\x00"):
        raise ValueError("unsupported TIFF header")
    n = struct.unpack_from("<H",blob,8)[0]
    end = 10 + 12*n + 4
    if n != len(SPEC) or end > len(blob) or blob[end-4:end] != b"\0"*4:
        raise ValueError("expected one complete directory")
    seen, extents = {}, []
    for i in range(n):
        entry = 10+12*i
        tag,kind,count = struct.unpack_from("<HHI",blob,entry)
        if tag in seen or SPEC.get(tag) != (kind,count):
            raise ValueError("unsupported or duplicate field")
        fmt = "<"+FORMATS[kind]*count
        size = struct.calcsize(fmt)
        location = entry+8
        if size > 4:
            location = struct.unpack_from("<I",blob,location)[0]
            if location % 2 or location < end or location+size > len(blob):
                raise ValueError("invalid tag-data offset")
            extents.append((location,location+size))
        seen[tag] = struct.unpack_from(fmt,blob,location)
    if any(seen[k] != (v,) for k,(_,v) in SCALARS.items()):
        raise ValueError("unsupported pixel or strip flags")
    off = seen[273][0]
    extents.append((off,len(blob)))
    if (off < end or off+32 != len(blob) or
            any(b > c for (_,b),(c,_) in zip(sorted(extents),sorted(extents)[1:]))):
        raise ValueError("invalid or overlapping strip")
    if (seen[33550],seen[33922],seen[34735]) != (SCALE,TIE,KEYS):
        raise ValueError("unsupported transform or CRS keys")
    sx,sy,_ = seen[33550]
    i,j,_,x,y,_ = seen[33922]
    return {"shape":[seen[257][0],seen[256][0]],
            "pixels":list(struct.unpack_from("<16h",blob,off)),
            "epsg":seen[34735][-1],
            "first_pixel_center":[x+(0.5-i)*sx,y-(0.5-j)*sy]}


def main():
    blob = encode_geotiff(list(range(16)))
    data = decode_geotiff(blob)
    if data != {"shape":[4,4],"pixels":list(range(16)),"epsg":4326,
                "first_pixel_center":[10.25,19.75]}:
        raise RuntimeError("legacy GeoTIFF result mismatch")
    print(json.dumps({"artifact_hex":blob.hex(),
                      "artifact_sha256":hashlib.sha256(blob).hexdigest(),
                      "rasterio_ran":False,"recovered":data},
                     sort_keys=True,separators=(",",":"),allow_nan=False))


if __name__ == "__main__":
    main()
