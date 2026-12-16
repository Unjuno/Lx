"""Independent structural and numeric check for the two returned files; no LX imports."""
from base64 import b64decode
from hashlib import sha256
import json
import struct
import sys
import zlib

# Separate netCDF-C 4.9.3 output and GDAL-verified DEFLATE raster.
SOURCE = "39021d8591700a28fcec961522ac7ceab2b38a758f1f9f694063e8b40ca0127f"
NET = "45a04ed24aea80f7d309e8eb9ef65b2ee4973dd4e44483a56cfcec62cc60120d"
MAP = "0c7a09dadc5b109c7415c39ec19d0ca51bda3e491ca1380f8f4276512d3a1cbe"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def unpack(blob, expected):
    stream = zlib.decompressobj()
    data = stream.decompress(blob, expected + 1)
    check(len(data) == expected and stream.eof and not stream.unconsumed_tail
          and not stream.unused_data, "stream extent")
    return data


def tiff(blob):
    check(len(blob) == 393 and blob[:4] == b"II*\x00", "classic TIFF")
    pos, = struct.unpack_from("<I", blob, 4)
    n, = struct.unpack_from("<H", blob, pos)
    check(n == 16, "directory length")
    fields = {}
    for i in range(n):
        offset = pos + 2 + 12*i
        key, kind, count, addr = struct.unpack_from("<HHII", blob, offset)
        check(key not in fields and 1 <= count <= 20, "directory count")
        fmt = "<" + {3: "H", 4: "I", 5: "II", 12: "d"}[kind]*count
        fields[key] = struct.unpack_from(fmt, blob, offset+8 if struct.calcsize(fmt) <= 4 else addr)
    check([fields[key][0] for key in (256, 257, 258, 259, 277, 278, 339)]
          == [3, 4, 16, 8, 1, 2, 2], "expected Int16")
    check(fields[33550] == (0.375, 0.5, 0) and fields[33922] == (0, 0, 0, -74, 52, 0),
          "pixel scale or tie point")
    check(fields[34735] == (1,1,0,4, 1024,0,1,2, 1025,0,1,1, 2048,0,1,4326, 2054,0,1,9102),
          "CRS")
    strips = [unpack(blob[at:at+size], 12) for at, size in zip(fields[273], fields[279], strict=True)]
    return list(struct.unpack("<12h", b"".join(strips)))


def netcdf(blob):
    check(blob[:9] == b"\x89HDF\r\n\x1a\n\x02", "HDF5 header")
    check(struct.unpack_from("<QQQQ", blob, 905) == (4, 3, 4, 3), "dimensions")
    check(struct.unpack_from("<IIQQQQ", blob, 6168) == (35, 0, 0, 0, 0, 8760), "B-tree key")
    shuffled = unpack(blob[8760:], 48)
    return [int.from_bytes(shuffled[i::12], "little", signed=True) for i in range(12)]


def verify(data):
    grid, image = data["grid"], data["map"]
    check(len(grid["file"]) <= 1200 and len(image["tiff"]) <= 700, "envelope")
    nc = unpack(b64decode(grid["file"], validate=True), 8795)
    tif = b64decode(image["tiff"], validate=True)
    # Sum each affine row over three consecutive columns analytically.
    blocks = [sum(3*(x*x + (x-9)*(3*c+1)) for x in (2*r, 2*r+1))
              for r in range(4) for c in range(3)]
    check(tiff(tif) == netcdf(nc) == blocks, "independent block sums")
    check(sha256(nc).hexdigest() == NET and sha256(tif).hexdigest() == MAP, "file fingerprints")
    r, c = divmod(blocks.index(max(blocks)), 3)
    expected = {
        "grid": dict(shape=[4,3], input_sha256=SOURCE, sha256=NET, file=grid["file"],
                     total=sum(blocks), maximum=max(blocks)),
        "map": dict(shape=[4,3], epsg=4326, first_center=[-73.8125,51.75],
                    maximum=max(blocks), maximum_center=[-74+(c+0.5)*0.375,52-(r+0.5)*0.5],
                    pixel_sum=sum(blocks), sha256=MAP, tiff=image["tiff"]),
        "recovered": NET,
    }
    check(json.dumps(data, sort_keys=True, allow_nan=False) == json.dumps(expected, sort_keys=True),
          "result envelope")
    return dict(cells=blocks, sum=sum(blocks), epsg=4326, peak=expected["map"]["maximum_center"],
                netcdf_bytes=len(nc), tiff_bytes=len(tif), netcdf_sha256=NET, tiff_sha256=MAP)


if __name__ == "__main__":
    print(json.dumps(verify(json.load(sys.stdin)), sort_keys=True))
