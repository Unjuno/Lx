"""Independent netCDF-C 4.9.3 reference writer for small signed, shuffled, compressed grids."""
import ctypes as c
import hashlib
import json
from pathlib import Path
import tempfile

LIB = c.CDLL("libnetcdf.so.22")
LIB.nc_strerror.restype = c.c_char_p
LIB.nc_inq_libvers.restype = c.c_char_p
NC_NETCDF4, NC_NOCLOBBER, NC_INT = 0x1000, 4, 4


def call(name, *args):
    code = getattr(LIB, name)(*args)
    if code:
        raise RuntimeError(name, LIB.nc_strerror(code))


def fresh(h, w, values, root):
    if len(values) != h*w or not (1 <= h <= 64 and 1 <= w <= 64):
        raise ValueError("reference dimensions")
    fd, vid = c.c_int(), c.c_int()
    path = root / f"x-{h}-{w}.nc"
    call("nc_create", str(path).encode(), NC_NETCDF4 | NC_NOCLOBBER, c.byref(fd))
    try:
        dims = (c.c_int*2)()
        for k, (name, n) in enumerate(((b"x", h), (b"y", w))):
            did = c.c_int()
            call("nc_def_dim", fd, name, c.c_size_t(n), c.byref(did))
            dims[k] = did.value
        call("nc_def_var", fd, b"a", NC_INT, 2, dims, c.byref(vid))
        call("nc_def_var_deflate", fd, vid, 1, 1, 4)
        call("nc_enddef", fd)
        call("nc_put_var_int", fd, vid, (c.c_int*len(values))(*values))
    finally:
        call("nc_close", fd)
    return path.read_bytes()


def cases():
    for h, w, bx, by, cells in (
        (3, 4, 2, 2, list(range(12))),
        (5, 7, 2, 3, [x*(x+y) - 9*y for x in range(5) for y in range(7)]),
        (1, 5, 1, 2, [-2147483648, 2147483647, -3, 1, 7]),
    ):
        nx = (h+bx-1)//bx
        ny = (w+by-1)//by
        bins = [0] * (nx*ny)
        for position, value in enumerate(cells):
            i, j = divmod(position, w)
            bins[(i//bx)*ny + j//by] += value
        yield h, w, cells, nx, ny, bins


def reference():
    for h, w, original, nx, ny, expected in cases():
        with tempfile.TemporaryDirectory() as tmp:
            source = fresh(h, w, original, Path(tmp))
            result = fresh(nx, ny, expected, Path(tmp))
            yield [h, w, hashlib.sha256(source).hexdigest(), len(source), nx, ny,
                   hashlib.sha256(result).hexdigest(), len(result), expected]


if __name__ == "__main__":
    print(json.dumps(dict(native=LIB.nc_inq_libvers().decode(), refs=list(reference())), indent=2))
