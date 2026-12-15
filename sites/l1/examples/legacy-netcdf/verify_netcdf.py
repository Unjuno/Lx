#!/usr/bin/env python3
"""Independent native libnetcdf/HDF5 reader of fixed LX-written NetCDF4 bytes."""
import argparse
import ctypes as c
import ctypes.util
import hashlib
import json
import os
from pathlib import Path
import struct
import zlib

LEGACY = tuple(range(12))
SIGNED = (-2147483648, -1000000000, -123, -1, 0, 255,
          256, 1023, 65535, 65536, 1000000000, 2147483647)

def inspect(path, expected):
    nc = c.CDLL(ctypes.util.find_library("netcdf") or "libnetcdf.so.22")
    nc.nc_strerror.restype = c.c_char_p
    nc.nc_inq_libvers.restype = c.c_char_p
    def check(code):
        if code != 0:
            raise ValueError(nc.nc_strerror(code).decode())
    ident, fmt, ndims, nvars, var, dtype, rank = (c.c_int() for _ in range(7))
    check(nc.nc_open(os.fsencode(path), 0, c.byref(ident)))
    try:
        check(nc.nc_inq_format(ident, c.byref(fmt)))
        check(nc.nc_inq_ndims(ident, c.byref(ndims)))
        check(nc.nc_inq_nvars(ident, c.byref(nvars)))
        if (fmt.value, ndims.value, nvars.value) != (3, 2, 1):
            raise ValueError("expected enhanced NETCDF4 with two dimensions and one variable")
        check(nc.nc_inq_varid(ident, b"a", c.byref(var)))
        check(nc.nc_inq_vartype(ident, var, c.byref(dtype)))
        check(nc.nc_inq_varndims(ident, var, c.byref(rank)))
        if (dtype.value, rank.value) != (4, 2):
            raise ValueError("expected signed int32 rank-2 variable")
        dims = (c.c_int * 2)()
        check(nc.nc_inq_vardimid(ident, var, dims))
        shape = []
        for dim, name in zip(dims, (b"x", b"y"), strict=True):
            buffer, size = c.create_string_buffer(257), c.c_size_t()
            check(nc.nc_inq_dim(ident, dim, buffer, c.byref(size)))
            if buffer.value != name:
                raise ValueError("unexpected dimension name or order")
            shape.append(size.value)
        if shape != [3, 4]:
            raise ValueError("unexpected shape")
        shuffle, enabled, level, storage = (c.c_int() for _ in range(4))
        chunks = (c.c_size_t * 2)()
        check(nc.nc_inq_var_deflate(ident, var, c.byref(shuffle), c.byref(enabled), c.byref(level)))
        check(nc.nc_inq_var_chunking(ident, var, c.byref(storage), chunks))
        if (shuffle.value, enabled.value, level.value, storage.value, list(chunks)) != (1, 1, 4, 0, [3, 4]):
            raise ValueError("wrong shuffle/DEFLATE level/chunk shape")
        values = (c.c_int * 12)()
        check(nc.nc_get_var_int(ident, var, values))
        if tuple(values) != tuple(expected):
            raise ValueError("all twelve read-back integers do not match")
    finally:
        check(nc.nc_close(ident))
    hdf = c.CDLL(ctypes.util.find_library("hdf5_serial") or "libhdf5_serial.so.310")
    hid, hsize = c.c_int64, c.c_uint64
    for name, ret, args in (
        ("H5Fopen", hid, [c.c_char_p, c.c_uint, hid]),
        ("H5Dopen2", hid, [hid, c.c_char_p, hid]),
        ("H5Dget_chunk_info_by_coord", c.c_int, [hid, c.POINTER(hsize), c.POINTER(c.c_uint),
                                                c.POINTER(hsize), c.POINTER(hsize)]),
        ("H5Dclose", c.c_int, [hid]), ("H5Fclose", c.c_int, [hid]),
    ):
        fn = getattr(hdf, name)
        fn.restype, fn.argtypes = ret, args
    file = hdf.H5Fopen(os.fsencode(path), 0, 0)
    if file < 0:
        raise ValueError("cannot open HDF5 container")
    try:
        dataset = hdf.H5Dopen2(file, b"a", 0)
        if dataset < 0:
            raise ValueError("cannot open HDF5 dataset")
        try:
            mask, offset, size = c.c_uint(), hsize(), hsize()
            if hdf.H5Dget_chunk_info_by_coord(dataset, (hsize * 2)(0, 0), c.byref(mask),
                                              c.byref(offset), c.byref(size)) < 0:
                raise ValueError("cannot inspect compressed HDF5 chunk")
        finally:
            if hdf.H5Dclose(dataset) != 0:
                raise ValueError("cannot close HDF5 dataset")
    finally:
        if hdf.H5Fclose(file) != 0:
            raise ValueError("cannot close HDF5 container")
    raw = Path(path).read_bytes()
    if mask.value or not 0 < size.value <= 64 or not 0 < offset.value <= len(raw) - size.value:
        raise ValueError("a declared filter was skipped or the chunk is missing")
    payload = raw[offset.value:offset.value + size.value]
    stream = zlib.decompressobj()
    shuffled = stream.decompress(payload, 49)
    if not stream.eof or stream.unused_data or stream.unconsumed_tail or len(shuffled) != 48:
        raise ValueError("invalid or trailing bytes in exact DEFLATE chunk")
    unshuffled = bytes(shuffled[plane * 12 + item] for item in range(12) for plane in range(4))
    if struct.unpack("<12i", unshuffled) != tuple(expected):
        raise ValueError("raw filtered chunk does not match expected int32 values")
    return {
        "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
        "reader": "netCDF-C " + nc.nc_inq_libvers().decode(),
        "format": "NETCDF4", "variable": "a", "dimensions": ["x", "y"], "shape": shape,
        "dtype": "int32", "values": list(values), "sum": sum(values),
        "chunk_shape": list(chunks), "deflate": True, "deflate_level": level.value,
        "shuffle": True, "filter_mask": mask.value, "compressed_chunk_bytes": size.value,
        "compressed_chunk_sha256": hashlib.sha256(payload).hexdigest(),
    }

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--signed", action="store_true")
    args = parser.parse_args()
    print(json.dumps(inspect(args.file, SIGNED if args.signed else LEGACY), sort_keys=True))
