"""Recover approved NetCDF4 outputs against independent netCDF-C references."""
from base64 import b64decode
from hashlib import sha256
import json
import struct
import sys
import zlib

# Generated separately by native_reference.py. Never import the LX writer here.
EXPECTED = [
    (3, 4, "f6868cfa8a9a95e0298ea143d79cae4ca510143269597b48759291e1c54cd5e2", 8783,
     2, 2, "00e86deb78afa8d2939f13516bbbd0d92104f17f4ba769732e51092b47b8574e", 8774,
     [10, 18, 17, 21]),
    (5, 7, "a8da95b114104cc4ae276e9d3c9fe065140a00076f39d4cbf4aeb99136a49beb", 8819,
     3, 3, "14047c648cef4b686afef4d2651f0f8a22619bd12c011dbaa25bc1fa341aea64", 8785,
     [-48, -201, -101, 0, -117, -65, 33, -12, -14]),
    (1, 5, "98302186168fd4e04dfc26fc11261f31ccf5ae88763409b7723830db293ac2ce", 8783,
     1, 3, "49eb9541953af0e478adf0aaf3effc7304d5083ace79a85c055e7644f4cd7eb2", 8776,
     [-1, -2, 7]),
]


def require(ok, label):
    if not ok:
        raise ValueError(label)


def unpack(blob, size):
    stream = zlib.decompressobj()
    data = stream.decompress(blob, size+1)
    require(len(data) == size and stream.eof and not stream.unused_data
            and not stream.unconsumed_tail, "wrong stream")
    return data


def outputs(data):
    recovered, records = [], []
    for result, ref in zip(data["records"], EXPECTED, strict=True):
        h, w, original, original_length, nx, ny, output, length, expected = ref
        encoded = result["file"]
        require(type(encoded) is str and len(encoded) <= 1200, "file envelope")
        raw = unpack(b64decode(encoded, validate=True), length)
        require(raw[:9] == b"\x89HDF\r\n\x1a\n\x02", "HDF5 header")
        require(struct.unpack_from("<Q", raw, 28)[0] == length, "file end")
        require(struct.unpack_from("<QQQQ", raw, 905) == (nx, ny, nx, ny), "variable shape")
        require(struct.unpack_from("<II", raw, 1016) == (nx, ny), "chunk shape")
        require(struct.unpack_from("<4sBBH", raw, 6144) == (b"TREE", 1, 0, 1), "index")
        size, mask, x, y, z, offset = struct.unpack_from("<IIQQQQ", raw, 6168)
        require((size, mask, x, y, z, offset) == (length-8760, 0, 0, 0, 0, 8760), "chunk key")
        require(struct.unpack_from("<QQ", raw, 6216) == (nx, ny), "right key")
        count = nx * ny
        shuffled = unpack(raw[offset:], 4*count)
        values = [int.from_bytes(shuffled[i::count], "little", signed=True) for i in range(count)]
        require(values == expected, "independent integer sums")
        require(sha256(raw).hexdigest() == output, "native bytes")
        recovered.append(raw)
        records.append(dict(shape=[nx, ny], total=sum(values), maximum=max(values),
                            input_sha256=original, sha256=output, file=encoded))
    want = dict(h5netcdf="1.8.3", pyfive="1.2.0", overflow_rejected=True, records=records)
    require(json.dumps(data, sort_keys=True, allow_nan=False) == json.dumps(want, sort_keys=True),
            "result envelope")
    return recovered


def verify(data):
    result = outputs(data)
    return dict(verified=len(result), input_cells=sum(r[0]*r[1] for r in EXPECTED),
                output_cells=sum(r[4]*r[5] for r in EXPECTED),
                sums=[sum(r[-1]) for r in EXPECTED],
                input_chunk_sizes=[r[3]-8760 for r in EXPECTED],
                output_chunk_sizes=[len(raw)-8760 for raw in result])


if __name__ == "__main__":
    print(json.dumps(verify(json.load(sys.stdin)), sort_keys=True))
