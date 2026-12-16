"""Move integral cell counts from one NetCDF4 grid to a coarsened GeoTIFF and back."""
from base64 import b64decode
from hashlib import sha256
import json
import sys
import zlib

if sys.platform == "wasi":
    sys.path[:0] = ["/work/project.zip", "/work/dependencies.zip"]

import lx_netcdf as net
import lx_raster as geo


def map_bins(rows, block_x, block_y, west, north, dx, dy):
    # Values are counts, not densities. x is the row index; y is the column index.
    if not (type(block_x) is int and type(block_y) is int and 1 <= block_x <= 64 and 1 <= block_y <= 64):
        raise ValueError("block sizes")
    if not (type(rows) is list and rows and type(rows[0]) is list and rows[0]):
        raise ValueError("empty grid")
    if len(rows) % block_x or len(rows[0]) % block_y:
        raise ValueError("partial edge pixels cannot use a uniform transform")
    if not all(type(v) in (int, float) and 0 < v <= 360 for v in (dx, dy)):
        raise ValueError("invalid pixel size")
    reduced = net.coarsen(rows, block_x, block_y)
    compressed_grid = zlib.decompress(b64decode(reduced["file"], validate=True))
    bins = net.recover_grid(compressed_grid)
    image = geo.analyze(bins.tolist(), west, north, dx*block_y, dy*block_x)
    pixels, _ = geo.recover_generated(b64decode(image["tiff"], validate=True))
    remade = net.encode(pixels.tolist())
    if (image["pixel_sum"] != reduced["total"] or image["maximum"] != reduced["maximum"]
            or remade != compressed_grid):
        raise ValueError("cross-format mismatch")
    return {"grid": reduced, "map": image, "recovered": sha256(remade).hexdigest()}


def main():
    if "project.zip/" not in geo.tifffile.__file__:
        raise ValueError("wrong TIFF origin")
    modules = (geo, net, net.h5netcdf, net.pyfive, net.packaging, net.typing_extensions, geo.attrs, geo.affine)
    if not all("dependencies.zip/" in pkg.__file__ for pkg in modules):
        raise ValueError("wrong dependency origin")
    if {"h5py", "h5pyd", "rasterio", "netCDF4", "imagecodecs", "fsspec"} & sys.modules.keys():
        raise ValueError("native imports")
    # Non-square blocks expose row/column swaps in the transform.
    grid = [[i*i - 9*j + i*j for j in range(9)] for i in range(8)]
    result = map_bins(grid, 2, 3, -74, 52, 0.125, 0.25)
    print(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
