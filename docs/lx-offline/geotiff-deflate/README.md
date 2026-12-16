# Create a compressed georeferenced raster without a template

[probe.py](probe.py) accepts a rectangular matrix of signed Int16 values, the **western and northern edges** in degrees, and **positive** longitude/latitude pixel sizes. It writes a new, single-band, north-up GeoTIFF with real `tifffile.imwrite`, DEFLATE compression, and EPSG:4326 pixel-is-area tags. It reads its own bytes with `tifffile.TiffFile`; `affine.Affine` converts row/column positions into longitude and latitude at pixel centers.

This reproduces the [historical Rasterio calculation](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py) and extends it to other grid sizes, origins and spacings. **Rasterio did not run.** No old image, file template, fixed offsets, or original result bytes are required to write a grid.

## Inputs and results

Use `analyze(rows, west, north, dx, dy)` for an in-memory readback plus pixel sum, first pixel center, maximum value and its location. Ties select the first maximum in row-major order. The `tiff` field is base64 of the complete GeoTIFF. Use `write_grid(...)` if you just need the binary file. `recover_generated` accepts outputs generated here, not arbitrary uploaded files.

| Grid | Sum | First center (lon, lat) | Maximum | Location | Strips |
| --- | ---: | --- | ---: | --- | ---: |
| Legacy 4 × 4 | 120 | (10.25, 19.75) | 15 | (11.75, 18.25) | 2 |
| 3 × 5 with both signed endpoints | 73 | (−71.875, −5.375) | 32,767 | (−71.125, −6.125) | 2 |
| 5 × 2 with a tied maximum | 1,914 | (130.5, 42.4375) | 999 | (131.5, 42.1875) | 3 |

Host scope: lists of 1–64 rows and 1–64 columns of integers in [−32,768, 32,767]. No antimeridian crossing, projected coordinates, rotation, nodata semantics, arbitrary TIFF parsing, or multiple bands. The gate's 4,000-byte stdout ceiling is **not** sufficient to return every possible grid in base64. The producer bounds and the guest's transport limit are separate.

## Evidence

The [host outputs](host.json) were checked by a [standard-library TIFF reader](oracle.py) and independently opened by [GDAL 3.10.3](gdal-host.json), validating the CRS, transform, DEFLATE mode, signed type, 41 cell centers and 41 values. [Host-only trials](grid_checks.py) covered 36 more grids, 10,640 pixels and 18 invalid inputs. [Negative controls](mutation_check.py) reject 78 changes including damaged strip data and incorrect geotags, even when the envelope checksum is recomputed.


[One offline WASI start](receipts/started.json) → [verified terminal](receipts/terminal.json). Exit 0, no stderr, 247,643,111 of 650,000,000 fuel. Wall time 2.930728 s including Node startup. The linear memory cap was 96 MiB (40 MiB initial, not measured peak). The actual 2,274-byte stdout matches the host output byte-for-byte. GDAL independently read both streams; both readbacks matched [gdal-host.json](gdal-host.json), SHA-256 `7a62c00bb207cf9fa7950615e38f683e775d1e9ec1c7f38053873e53de3d4461`. This is the original pinned v35 archive route, **not** a Sites run. The public reconstruction below is a separate route to the same runtime, loader and shim, not a second guest result.

```text
SHA-256
started   a14e46f16003c448e25dbadafe0d4c364b3d915d88f48ead7bcb0cfcc64da950
terminal  812d01a4dc694f06302bee0ec034072ae80fdd892cdeba3f5448875e3c6abff8
stdout    f55e89e59789765a6b131106a7f2fda715d24ecfb3c347c50026ef2d9a339194
```

From this directory, compare the receipt chain and extract all three actual guest images **without starting a guest**:

```sh
set -eu
dest=$(mktemp -d)
python3 -IB - "$dest" <<'PY'
from base64 import b64decode
from hashlib import sha256
import json, runpy, sys
from pathlib import Path
start = Path("receipts/started.json").read_bytes()
terminal = Path("receipts/terminal.json").read_bytes()
assert sha256(terminal).hexdigest() == "812d01a4dc694f06302bee0ec034072ae80fdd892cdeba3f5448875e3c6abff8"
result = json.loads(terminal)
assert result["verified"] and sha256(start).hexdigest() == result["started_sha256"]
assert result["stdout"].encode() == Path("host.json").read_bytes()
data = json.loads(result["stdout"])
assert json.loads(json.dumps(runpy.run_path("oracle.py")["audit"](data))) == result["oracle"]
for i, record in enumerate(data["records"]):
    with (Path(sys.argv[1]) / f"grid-{i}.tif").open("xb") as target:
        target.write(b64decode(record["tiff"], validate=True))
print("Recovered three rasters in", sys.argv[1])
PY
```

The optional fresh-run flags require Node v24.24.0, an independently approved job and a new durable directory: `--run --journal /path/to/new/directory`. Never retry an unresolved start under a new path.
## Public rebuild

Use Python 3.12.16 and zlib 1.4 for the byte-pinned archives. From the LX checkout root:

```sh
set -eu
work=$(mktemp -d)
task="$PWD/docs/lx-offline/geotiff-deflate"
git clone --depth 1 --branch v2026.12.12 https://github.com/cgohlke/tifffile.git "$work/tifffile"
git clone --depth 1 --branch 3.0.1 https://github.com/rasterio/affine.git "$work/affine"
git clone --depth 1 --branch 26.1.0 https://github.com/python-attrs/attrs.git "$work/attrs"
test "$(git -C "$work/tifffile" rev-parse HEAD)" = dd50937018a11e07a42a8ed966932153947eb9bd
test "$(git -C "$work/affine" rev-parse HEAD)" = b05b2b0e7c2cc87949c9b9d18e4d0e51b9f52840
test "$(git -C "$work/attrs" rev-parse HEAD)" = 7bfc49e9b22d5ba25b6e429524c3d49fee27cb36
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile meshio
cd "$work"
python3 -IB "$task/build.py" tifffile affine attrs
python3 -IB "$task/gate.py" --runtime runtime --project-zip project.zip --dependencies-zip dependencies.zip
```

Expect `preflight`, `instances: 0` without compilation or execution. [build.py](build.py) verifies [29 original Git blobs](sources.json) and preserves their licenses. The 237,696-byte project ZIP carries upstream tifffile core, GeoKey database and fallback codecs, not unrelated optional plugins. The 61,498-byte dependency ZIP carries affine and attrs. These are unmodified Python sources, not installed wheels.

### Try your own grid on the host

With NumPy 2.3.5 and neither imagecodecs nor Rasterio installed, continue in the work directory:

```sh
PYTHONPATH=project.zip:dependencies.zip python3 -BP "$task/grid_checks.py"
PYTHONPATH=project.zip:dependencies.zip python3 -BP - "$task/probe.py" <<'PY'
import runpy, sys
api = runpy.run_path(sys.argv[1])
result = api["analyze"]([[3,-1,5],[8,7,-2]], 10, 20, 0.25, 0.5)
print(result["pixel_sum"], result["maximum"], result["maximum_center"])
PY
```

Expected: `20 8 (10.125, 19.25)`. This host example does not change the approved, hash-pinned guest.

## Recheck without a guest

From the directory containing this README:

```sh
python3 -IB oracle.py < host.json
python3 -IB mutation_check.py < host.json
# Optional: GDAL command-line utilities, host only
python3 -IB gdal_readback.py < host.json
```
