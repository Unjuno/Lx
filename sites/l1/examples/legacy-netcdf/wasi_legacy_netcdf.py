"""Write one NetCDF4 3x4 little-endian int32 variable via a fixed HDF5 layout.

The pinned template is metadata, with no usable sample chunk. Only the v1
B-tree's stored chunk length and the preallocated raw chunk region are filled.
Guest filesystem stays read-only; the runner returns exact file bytes in a
compressed stdout envelope. This is not a general NetCDF4 writer.
"""
import base64
import hashlib
import json
import struct
import zlib

_SKELETON_B64 = "eNrtmM9r02AYx9/3bVpCl25VOztFMCuCh42y2U7mobCSprbYpdL2NJSS2YwG1lbauDkQ9CZePXrz4F/g/gBvXgSPXj172cVbEc2b932TpluRXWTC86FN8ub99X2+7/OmJW8qpXIifj1OZBkJfnNGGVZe4/c/j79/rFdKDaIcE1YViUx1mSZOEKb1ySQ9jqOsdY/3iqXoEUuYl/FRjoRriKgxD/lUizeQRGfGM+dEl9GZfDl+/MKTn9jE2BufYIxFBP45RRVfWr7pTYOQitIySr90r6JeLJE4i+Ubq0ZvUViXNFOXssLmiSGZNtVqxWYTXaHmUCnut1Td1o1mtW60m1qxpiNlxw3c7RBlHYzitu613+LtW117pLofU+1bjlYqqx27Z/VH9qCv7j5z1P7ACaoOzKFt7u5bWVWQQ1QQccefRwodv21YzpPOXr5k9+wOSrr5IBwgvoevP/xaPu0htwJJ5/TQjv7nHubP5yHL89hSd4t52ML4luchCfJQmspHv6zQ7pMjRuOelysSG/nV3FV6IoRajBG7K67ktDcGiaClYHiJf4XtZLbtOuuTcqNMBVFqg8GwY/dNxxqFY3VzQuQMmdiBNH7lEVuQBXfJUpPrVas2W+gaX0oqV+bZNT2S56IcXE+WaZuj+u0fda3yQPaeAxHsB8H7K/s0FKpgjSpo6GW9oRuazhTcJUxBx3TMkeUEUvzEQHIShWPFk8pcxLPK3zUx5fAsRcl/rkiUv/5MzFFF4jnrr9DzE6GJL/k82zhtQ3s4HDy1ho7tLjbdQRlu94E1pBoKd1b7XlYU8tl72dxqt7O3UVjPruezG+8X340RcCG5r9Vr7Bc6nCDi38DJ1OYT93MkPM6nBfASAAAAAAAAAAAAAC4qrYau05eEp16i/4XNTLg8/bpSAmsBAAAAAAAAxh+Sjkfg"
_SKELETON_SHA256 = "2a9aa382dec049b9e847364d2b40adee6688388877376599d3098245c00b4135"
_CHUNK_ADDRESS = 8760
_CHUNK_LENGTH = 6168
_CHUNK_CAPACITY = 59

def write_netcdf4(values):
    if (not isinstance(values, (list, tuple)) or len(values) != 12 or
        any(type(item) is not int or not -2**31 <= item < 2**31 for item in values)):
        raise ValueError("expected exactly 12 signed int32 values in row-major order")
    file = bytearray(zlib.decompress(base64.b64decode(_SKELETON_B64, validate=True)))
    if (len(file) != _CHUNK_ADDRESS + _CHUNK_CAPACITY or
        hashlib.sha256(file).hexdigest() != _SKELETON_SHA256):
        raise ValueError("NetCDF4 metadata skeleton mismatch")
    linear = struct.pack("<12i", *values)
    chunk = zlib.compress(b"".join(linear[plane::4] for plane in range(4)), level=4)
    if not 0 < len(chunk) <= _CHUNK_CAPACITY:
        raise ValueError("compressed chunk exceeds the reserved extent")
    struct.pack_into("<I", file, _CHUNK_LENGTH, len(chunk))
    file[_CHUNK_ADDRESS:_CHUNK_ADDRESS + len(chunk)] = chunk
    return bytes(file)

def encoded_file(values):
    file = write_netcdf4(values)
    return {
        "bytes": len(file), "sha256": hashlib.sha256(file).hexdigest(),
        "zlib_base64": base64.b64encode(zlib.compress(file, 9)).decode("ascii"),
    }

if __name__ == "__main__":
    variation = [-2147483648, -1000000000, -123, -1, 0, 255, 256, 1023,
                 65535, 65536, 1000000000, 2147483647]
    print(json.dumps({
        "legacy": encoded_file(list(range(12))), "signed": encoded_file(variation),
        "netcdf4_python_package_ran": False
    }, separators=(",", ":"), sort_keys=True))
