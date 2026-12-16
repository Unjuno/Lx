"""Optional independent host verification, never a WASI runtime dependency."""
from base64 import b64decode
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

ref = runpy.run_path(str(Path(__file__).with_name("oracle.py")))
require = ref["require"]
env = dict(os.environ, GDAL_PAM_ENABLED="NO", PROJ_NETWORK="OFF")


def run(*argv):
    p = subprocess.run(argv, env=env, check=True, capture_output=True, text=True, timeout=10)
    require(not p.stderr, p.stderr)
    return p.stdout


def verify(data):
    report = ref["audit"](data)
    with TemporaryDirectory() as d:
        for i, (result, (grid, extent)) in enumerate(zip(data["records"], ref["CASES"], strict=True)):
            filename = Path(d) / f"grid-{i}.tif"
            with filename.open("xb") as f:
                f.write(b64decode(result["tiff"], validate=True))
            info = json.loads(run("gdalinfo", "-json", str(filename)))
            require(info["driverShortName"] == "GTiff", "driver")
            require(info["size"] == [len(grid[0]), len(grid)], "dimensions")
            require(len(info["bands"]) == 1 and info["bands"][0]["type"] == "Int16", "dtype")
            require(info["metadata"]["IMAGE_STRUCTURE"]["COMPRESSION"] == "DEFLATE", "compression")
            x, y, dx, dy = extent
            require(info["geoTransform"] == [x, dx, 0, y, 0, -dy], "transform")
            srs = run("gdalsrsinfo", "-o", "epsg", str(filename))
            require(re.findall(r"EPSG:(\d+)", srs) == ["4326"], "CRS")
            xyz = run("gdal_translate", "-q", "-of", "XYZ", str(filename), "/vsistdout/")
            values = [tuple(map(float, line.split())) for line in xyz.splitlines()]
            require(values == ref["centers"](grid, extent), "values or centers")
            report["cases"][i].update(epsg=4326, compression="DEFLATE", dtype="Int16", xyz=values)
    return dict(report, gdal=run("gdalinfo", "--version").strip())


if __name__ == "__main__":
    print(json.dumps(verify(json.load(sys.stdin)), sort_keys=True, indent=2))
