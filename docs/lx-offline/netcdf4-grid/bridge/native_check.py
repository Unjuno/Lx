"""Independent host check of mapped counts with Unidata and GDAL."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
import zlib


def compare(geo, net, result):
    native = runpy.run_path(str(net / "native_reference.py"))
    gdal = runpy.run_path(str(geo / "gdal_readback.py"))
    original = [x*(x+y) - 9*y for x in range(8) for y in range(9)]
    cells = [[0]*3 for _ in range(4)]
    for index, count in enumerate(original):
        x, y = divmod(index, 9)
        cells[x//2][y//3] += count
    with tempfile.TemporaryDirectory() as tmp:
        first = native["fresh"](8, 9, original, Path(tmp))
        second = native["fresh"](4, 3, sum(cells, []), Path(tmp))
    if not (sha256(first).hexdigest() == result["grid"]["input_sha256"]
            and second == zlib.decompress(b64decode(result["grid"]["file"], validate=True))
            and sha256(second).hexdigest() == result["grid"]["sha256"] == result["recovered"]):
        raise ValueError("independent native bytes")
    # Write the TIFF to a temporary file and interrogate GDAL, not tifffile.
    run = gdal["run"]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "counts.tif"
        with path.open("xb") as stream:
            stream.write(b64decode(result["map"]["tiff"], validate=True))
        meta = json.loads(run("gdalinfo", "-json", str(path)))
        crs = run("gdalsrsinfo", "-o", "epsg", str(path)).strip()
        xyz = [list(map(float, line.split())) for line in
               run("gdal_translate", "-q", "-of", "XYZ", str(path), "/vsistdout/").splitlines()]
    if not (meta["size"] == [3, 4] and meta["bands"][0]["type"] == "Int16"
            and meta["metadata"]["IMAGE_STRUCTURE"]["COMPRESSION"] == "DEFLATE"
            and meta["geoTransform"] == [-74, 0.375, 0, 52, 0, -0.5] and crs == "EPSG:4326"):
        raise ValueError("GDAL structure")
    expected = [[-74 + (j+0.5)*0.375, 52 - (i+0.5)*0.5, value]
                for i, row in enumerate(cells) for j, value in enumerate(row)]
    if xyz != expected:
        raise ValueError("GDAL pixel coordinates or values")
    return dict(gdal=run("gdalinfo", "--version").strip(),
                netcdf=native["LIB"].nc_inq_libvers().decode(), xyz=xyz, crs=crs,
                input_bytes=len(first), output_bytes=len(second),
                source=sha256(first).hexdigest(), recovered=sha256(second).hexdigest())


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]), Path(sys.argv[2]), json.load(sys.stdin)),
                     sort_keys=True, indent=2))
