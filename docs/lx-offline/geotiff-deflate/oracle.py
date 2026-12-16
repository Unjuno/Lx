"""Pure standard-library GeoTIFF decoder for the single-image DEFLATE profile."""
import base64
import hashlib
import json
import struct
import sys
import zlib

CASES = [
    ([list(range(r*4, r*4+4)) for r in range(4)], (10, 20, 0.5, 0.5)),
    ([[-32768, 37, 0, -4, 1], [18, -25, 29, 32767, -2], [9, 12, -5, -6, 10]],
     (-72, -5, 0.25, 0.75)),
    ([[31, 31], [-12, 8], [-140, 999], [999, 2], [-15, 11]], (130, 42.5, 1, 0.125)),
]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def decode(data):
    require(len(data) <= 32768 and data[:4] == b"II*\x00", "classic little-endian TIFF")
    start, = struct.unpack_from("<I", data, 4)
    count, = struct.unpack_from("<H", data, start)
    end = start + 2 + count*12
    require(start >= 8 and 12 <= count <= 64 and end+4 <= len(data), "directory bounds")
    require(data[end:end+4] == b"\0"*4, "additional image")
    tags = {}
    for n in range(count):
        i = start + 2 + n*12
        key, kind, size, offset = struct.unpack_from("<HHII", data, i)
        require(key not in tags and 0 < size <= 64, "tag multiplicity")
        fmt = {3:"H", 4:"I", 5:"II", 12:"d"}[kind]
        spec = "<" + fmt*size
        length = struct.calcsize(spec)
        addr = i+8 if length <= 4 else offset
        require((length <= 4 or addr >= end+4) and addr+length <= len(data), "tag offset")
        tags[key] = struct.unpack_from(spec, data, addr)

    w, = tags[256]
    h, = tags[257]
    require(1 <= h <= 64 and 1 <= w <= 64, "shape")
    fixed = {258:16, 259:8, 262:1, 277:1, 278:min(h,2), 339:2}
    require(all(tags[k] == (v,) for k,v in fixed.items()), "DEFLATE Int16 strips")
    require(tags[34735] == (1,1,0,4, 1024,0,1,2, 1025,0,1,1, 2048,0,1,4326, 2054,0,1,9102), "GeoKeys")
    dx,dy,dz = tags[33550]
    i,j,k,west,north,z = tags[33922]
    require((i,j,k,z,dz) == (0,0,0,0,0) and dx>0 and dy>0, "tiepoint and scale")
    starts, sizes = tags[273], tags[279]
    require(len(starts) == len(sizes) == (h+1)//2, "strip count")
    pixels, prior = [], end+4
    for n,(pos,length) in enumerate(zip(starts,sizes,strict=True)):
        require(pos >= prior and length > 0 and pos+length <= len(data), "strip bounds")
        prior = pos+length
        expected = w * min(2,h-2*n)
        stream = zlib.decompressobj()
        raw = stream.decompress(data[pos:prior], 2*expected+1)
        require(len(raw) == 2*expected and stream.eof and not stream.unconsumed_tail
                and not stream.unused_data, "truncated or excessive strip")
        pixels.extend(struct.unpack("<" + str(expected) + "h", raw))
    return [pixels[i:i+w] for i in range(0, len(pixels), w)], (west,north,dx,dy), len(starts)


def centers(grid, extent):
    x,y,dx,dy = extent
    return [(x+(j+0.5)*dx, y-(i+0.5)*dy, value)
            for i,row in enumerate(grid) for j,value in enumerate(row)]


def verify(record, grid, extent):
    encoded = record["tiff"]
    require(isinstance(encoded,str) and len(encoded) <= 44000, "envelope")
    data = base64.b64decode(encoded, validate=True)
    decoded, transform, strips = decode(data)
    require(decoded == grid and transform == extent, "signed values or transform")
    xyz = centers(grid, extent)
    peak = max(xyz, key=lambda p:p[2])
    expected = dict(shape=[len(grid), len(grid[0])], epsg=4326, first_center=xyz[0][:2],
                    maximum=peak[2], maximum_center=peak[:2], pixel_sum=sum(p[2] for p in xyz),
                    sha256=hashlib.sha256(data).hexdigest(), tiff=encoded)
    require(json.dumps(record,sort_keys=True,allow_nan=False) == json.dumps(expected,sort_keys=True), "metrics")
    return dict(shape=expected["shape"], pixels=len(xyz), strips=strips, total=expected["pixel_sum"],
                maximum_center=expected["maximum_center"], bytes=len(data), sha256=expected["sha256"])


def audit(data):
    require(set(data) == {"tifffile","affine","records"}, "schema")
    require(data["tifffile"] == "2026.12.12" and data["affine"] == "3.0.1", "versions")
    return {"cases":[verify(r,*case) for r,case in zip(data["records"], CASES, strict=True)]}


if __name__ == "__main__":
    print(json.dumps(audit(json.load(sys.stdin)), sort_keys=True))
