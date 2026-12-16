"""Reduce a signed Int32 sensor grid, preserving every cell including partial edges."""
from base64 import b64decode, b64encode
from hashlib import sha256
from io import BytesIO
import json
import struct
import sys
import zlib

if sys.platform == "wasi":
    sys.path[:0] = ["/work/project.zip", "/work/dependencies.zip"]

import h5netcdf
import numpy as np
import packaging
import pyfive
import typing_extensions

# From schema.py: one zeroed field layout, not old chunk data or a saved result.
STRUCTURE = "eNrtmE9u00AUxt+MncoKbhsgJYCQMBG7VlFLUlQWkYgch0SkDkqyQqDIxa5qqUlQYgpISLBly5Idd+gBOAB7jtEDdAEzY09jOwQ2LCJ4PyWO7Zl5871v/jjyx2a9sZq9maWaBpIfEfJ6G2Z0mvUu1U9pUVwpSqpJmiwFwstzOX48z4S1h1GrlTw/EpVE1+RtmSZLqCxxXkddbdwClfdMFvYJV+CXfDt9/k7IX90jRMSnhJB0LSXPFV++c1t0A2BAQYPCe3aWEbko2TCX72ExfIKkLnWhLn1TxIcV0HhVs13r9eAqN4dLYd96a9+ye62OPeiZtbYF+lOWOGuQCRvYtX1L1H8Y1e8f+VODfRxj5AVmvWG4/tAbTf3xyDh4FRijcTArOnEmvnNw7JViqXJBlMVfA53HH9he8MI9rNT9oe9Cjs0H6QBNOPT3PPQz/5eHJOVhn5C7wkM67+GcpzpvHo+YyQovN9Uw8odL1/gPpdxiAuFdeaYVRAyqwPVkWDVmO11suxXanmdZ5mdZmuPxxPVHTuBNk7myOSHnTHzu8CT1Z+GArLMhy8fHq93q9eFGNJRcrhbNrnQkYZU2O49fyzods/lYE/uAQtLbmX7MU+EKtrmCrtWwupZtWqGC+zRU4DqBM/WCmZSLiQFaDpK5krgyhtyrEqtmKRSRlCK5z16M0JszqSka8rVw4Qxs88lk/NKbBD4bbL6CipHdJ96Ea6je2xqJWVGtlB6UyltH7uFudae0Uyntftn4fA7IUvLI7LTDJ3Rygsh/A2epxSfvl5PPBPi6jl4iCIIgCIIgCIIgyLLS71oWf0k49xL9D+wVf1+uorUIgiAIgiD/FD8BkrU5NQ=="
REFERENCE = "1368ee205611b85780029fc77a41cf7b0034b242bb38f506f619da2724e9a957"


def lookup3(data):
    """Hash a nonempty, little-endian HDF5 metadata block (Jenkins lookup3)."""
    word = 0xFFFFFFFF

    def rotate(value, bits):
        return ((value << bits) & word) | (value >> (32-bits))

    if not data:
        raise ValueError("empty metadata")
    a = b = c = (0xDEADBEEF + len(data)) & word
    for start in range(0, len(data), 12):
        block = data[start:start+12].ljust(12, b"\0")
        u, v, w = struct.unpack("<III", block)
        a, b, c = (a+u) & word, (b+v) & word, (c+w) & word
        if start+12 < len(data):
            for bits in (4, 6, 8, 16, 19, 4):
                a, b, c = b, (b+c) & word, ((a-c) & word) ^ rotate(c, bits)
    state = [a, b, c]
    for i, bits in enumerate((14, 11, 25, 16, 4, 14, 24)):
        destination = (i+2) % 3
        previous = state[destination-1]
        state[destination] = ((state[destination] ^ previous) - rotate(previous, bits)) & word
    return state[-1]


HEADERS = ((0, 44), (239, 559), (563, 883), (887, 1235), (1239, 1381), (1385, 1527))


def encode(rows):
    """Generate a new grid with variable shape and compressed length on one schema."""
    if not isinstance(rows, list) or not 1 <= len(rows) <= 64:
        raise ValueError("height")
    if not isinstance(rows[0], list) or not 1 <= len(rows[0]) <= 64:
        raise ValueError("width")
    h, w = len(rows), len(rows[0])
    if any(not isinstance(row, list) or len(row) != w for row in rows):
        raise ValueError("rows")
    values = [item for row in rows for item in row]
    if any(type(v) is not int or not -(2**31) <= v < 2**31 for v in values):
        raise ValueError("Int32")
    raw = zlib.decompress(b64decode(STRUCTURE, validate=True))
    if len(raw) != 8760 or sha256(raw).hexdigest() != REFERENCE:
        raise ValueError("metadata source")
    buf = bytearray(raw)
    # Update the two hidden dimension scales, including maximum sizes,
    # zero-allocation byte counts, and netCDF's text size annotations.
    for n, space, label, storage in ((h, 257, 497, 1259), (w, 581, 821, 1405)):
        struct.pack_into("<QQ", buf, space, n, n)
        buf[label:label+10] = f"{n:10d}".encode("ascii")
        struct.pack_into("<Q", buf, storage, 4*n)
    # Dataset current and maximum sizes, chunk layout and right-hand B-tree key.
    struct.pack_into("<QQQQ", buf, 905, h, w, h, w)
    struct.pack_into("<II", buf, 1016, h, w)
    struct.pack_into("<QQ", buf, 6216, h, w)
    # HDF5 shuffle puts the least-significant bytes of every value first.
    data = struct.pack(f"<{len(values)}i", *values)
    chunk = zlib.compress(b"".join(data[i::4] for i in range(4)), 4)
    struct.pack_into("<I", buf, 6168, len(chunk))
    struct.pack_into("<Q", buf, 28, len(buf)+len(chunk))
    for begin, end in HEADERS:
        struct.pack_into("<I", buf, end, lookup3(buf[begin:end]))
    return bytes(buf) + chunk


def recover_grid(raw):
    """Read our bounded output with h5netcdf + Pyfive; not a generic file validator."""
    with h5netcdf.File(BytesIO(raw), "r", backend="pyfive") as f:
        if not (f.backend == "pyfive" and set(f.variables) == {"a"}):
            raise ValueError("wrong reader or schema")
        var = f.variables["a"]
        if not (var.compression == "gzip" and var.compression_opts == 4 and var.shuffle):
            raise ValueError("filters")
        if not (var.dtype.kind == "i" and var.dtype.itemsize == 4):
            raise ValueError("expected Int32")
        names = tuple(var.dimensions)
        if names != ("x", "y") or set(f.dimensions) != {"x", "y"}:
            raise ValueError("dimension labels")
        h, w = (len(f.dimensions[d]) for d in names)
        if not (1 <= h <= 64 and 1 <= w <= 64 and tuple(var.shape) == (h, w)):
            raise ValueError("dimension lengths")
        array = var[:, :]
        if not np.array_equal(var[::2, ::2], array[::2, ::2]):
            raise ValueError("strided read")
        return array


def coarsen(rows, block_x, block_y):
    """Sum each rectangular block in Int64; overflow of the Int32 output is refused."""
    if any(type(n) is not int or not 1 <= n <= 64 for n in (block_x, block_y)):
        raise ValueError("block sizes")
    encoded = encode(rows)
    original = recover_grid(encoded)
    if original.tolist() != rows:
        raise ValueError("input readback")
    h, w = original.shape
    coarse = [[int(original[i:i+block_x, j:j+block_y].sum(dtype=np.int64))
               for j in range(0, w, block_y)] for i in range(0, h, block_x)]
    packed = encode(coarse)
    reread = recover_grid(packed)
    total = int(reread.sum(dtype=np.int64))
    if total != int(original.sum(dtype=np.int64)) or reread.tolist() != coarse:
        raise ValueError("output readback")
    return dict(shape=list(reread.shape), total=total, maximum=int(reread.max()),
                input_sha256=sha256(encoded).hexdigest(), sha256=sha256(packed).hexdigest(),
                file=b64encode(zlib.compress(packed, 9)).decode("ascii"))


def main():
    if not (all("project.zip/" in m.__file__ for m in (h5netcdf, pyfive))
            and all("dependencies.zip/" in m.__file__ for m in (typing_extensions, packaging))
            and not ({"h5py", "h5pyd", "netCDF4", "fsspec"} & sys.modules.keys())):
        raise ValueError("unexpected package origin")
    grids = [
        ([[4*i+j for j in range(4)] for i in range(3)], 2, 2),
        ([[i*i - 9*j + i*j for j in range(7)] for i in range(5)], 2, 3),
        ([[-(2**31), 2**31-1, -3, 1, 7]], 1, 2),
    ]
    records = [coarsen(*spec) for spec in grids]
    try:
        coarsen([[2**31 - 1, 1]], 1, 2)
    except ValueError as exc:
        if str(exc) != "Int32":
            raise
    else:
        raise AssertionError("overflow accepted")
    print(json.dumps(dict(h5netcdf=h5netcdf.__version__, pyfive=pyfive.__version__,
                          overflow_rejected=True, records=records),
                     sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
