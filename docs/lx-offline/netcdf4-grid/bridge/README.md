# Convert counts between NetCDF4 and GeoTIFF in one offline LX job

A single offline WASI guest created a compressed **8 × 9** signed field, loaded it with h5netcdf and Pyfive, summed six fine cells into each of **4 × 3** output bins, wrote and reread NetCDF4 and a georeferenced GeoTIFF, then rebuilt the **same NetCDF4 bytes** from those TIFF samples. There was no separate Linux process or native file service in the calculation.

The variable-sized [LX encoder](../probe.py) is shared with the [host reference tests](../README.md). The [TIFF code](../../geotiff-deflate/probe.py) uses actual tifffile and affine. It does not depend on Rasterio. The geographic origin and spacing are supplied **separately**; the NetCDF4 schema stores the array, not CRS or transform metadata.

## What the calculation means

[map_bins](probe.py) accepts a rectangular list of integral cell counts or signed changes. NetCDF `x` indexes rows north to south, `y` indexes columns west to east. A block spans `block_x` rows and `block_y` columns. The values are **totals**, not densities; summing a density would require area weighting. Blocks must exactly tile the grid: a partial edge cannot be assigned the same pixel spacing without changing its footprint. Every bin must fit Int16 for the raster. Out-of-range bins are rejected rather than clipped.

The test field is `i² − 9j + ij` (row `i`, column `j`, zero-based). Its northwestern edge is (−74°, 52°) with 0.125° longitude and 0.25° latitude per fine pixel. Grouping 2 × 3 cells changes those spacings to 0.375° and 0.5°. The geographic extent and signed total are preserved.

```text
 -48  -201  -354
   0  -117  -234
  96    15   -66
 240   195   150
```

The 72 input cells and the 12 output bins both sum to **−324**. The peak is **240** at longitude −73.8125°, latitude 50.25°. A separate [standard-library verifier](oracle.py) derives each block sum analytically. It manually reverses the byte shuffle and zlib compression of the NetCDF4 chunk, decodes both TIFF strips, and checks the two arrays, scale, tie point, EPSG:4326 tags and output digests.

## One guest, not two isolated package checks

[Start](receipts/started.json) → [terminal receipt](receipts/terminal.json). Exactly one instance, exit 0, empty stderr, 353,971,709 / 650,000,000 fuel. Wall time 3.386145 s including Node startup. The 96 MiB linear memory cap and 40 MiB initial allocation are not peak memory measurements. The 2,032-byte stdout matches [host.json](host.json) byte for byte and carries both complete files.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| NetCDF4 input (regenerated) | 8,869 | `39021d8591700a28fcec961522ac7ceab2b38a758f1f9f694063e8b40ca0127f` |
| NetCDF4 output and reconstruction | 8,795 | `45a04ed24aea80f7d309e8eb9ef65b2ee4973dd4e44483a56cfcec62cc60120d` |
| DEFLATE GeoTIFF | 393 | `0c7a09dadc5b109c7415c39ec19d0ca51bda3e491ca1380f8f4276512d3a1cbe` |

The [native cross-check](native_check.py) uses an independent cell-by-cell binning loop, writes NetCDF4 with **Unidata netCDF-C 4.9.3**, and reads the actual GeoTIFF with **GDAL 3.10.3**. Both tools are host-only. Their separate readbacks of the host and guest outputs were byte-identical, SHA-256 `abc4ca76fe51e5ac3c28fac4a532d6f78775ba452c135f0c1641483748f4dca3`. [Readback](native-host.json) includes every output cell and pixel center. [Additional host tests](host-checks.json) cover 9 layouts (8,626 source cells → 127 output pixels), 13 invalid inputs and 21 alterations whose outer hashes were updated. These extra cases did not run in WASI.

## Recover the guest files without running LX

From this directory, using only Python 3.12 or later:

```sh
set -eu
out=$(mktemp -d)
python3 -IB - "$out" <<'PY'
from base64 import b64decode
from hashlib import sha256
import json, runpy, sys, zlib
from pathlib import Path
path = Path(sys.argv[1])
terminal = Path("receipts/terminal.json").read_bytes()
assert sha256(terminal).hexdigest() == "5c78ba72102e4b954fe650a9de4ca449b20b7597b4ba857b054f724e49ec9fea"
receipt = json.loads(terminal)
assert receipt["verified"] and receipt["instances"] == 1
assert sha256(Path("receipts/started.json").read_bytes()).hexdigest() == receipt["started_sha256"]
payload = receipt["stdout"].encode()
assert payload == Path("host.json").read_bytes()
assert sha256(payload).hexdigest() == "11e4b581b22af280b220bb6e5b15b4d01f236299c77e0f1aaaf4a3f38789c6c2"
record = json.loads(payload)
assert runpy.run_path("oracle.py")["verify"](record) == receipt["oracle"]
with (path / "counts.nc").open("xb") as stream:
    stream.write(zlib.decompress(b64decode(record["grid"]["file"], validate=True)))
with (path / "counts.tif").open("xb") as stream:
    stream.write(b64decode(record["map"]["tiff"], validate=True))
print(path)
PY
# Optional native check (libnetcdf.so.22 and GDAL command-line utilities):
python3 -IB native_check.py ../../geotiff-deflate .. < host.json | cmp native-host.json -
```

## Public rebuild

From the repository root, first follow the [NetCDF source build](../../h5netcdf-calibration/#rebuild-from-public-sources) and the [GeoTIFF source build](../../geotiff-deflate/#public-rebuild) in **different** temporary directories. No guest execution is necessary. Use absolute paths for each variable below. Let `net` and `geo` be the respective directories containing their two ZIPs, and `runtime` the output of `recover_v38.py --profile meshio`. Use Python 3.12.16 with zlib 1.4 to reproduce the byte pins.

```sh
set -eu
task="$PWD/docs/lx-offline/netcdf4-grid/bridge"
work=$(mktemp -d)
mkdir "$work/net" "$work/geo"
cp "$net/project.zip" "$net/dependencies.zip" "$task/../probe.py" "$work/net/"
cp "$geo/project.zip" "$geo/dependencies.zip" "$task/../../geotiff-deflate/probe.py" "$work/geo/"
cd "$work"
python3 -IB "$task/build.py" geo net
python3 -IB "$task/gate.py" --runtime "$runtime" --project-zip project.zip --dependencies-zip dependencies.zip
```

[build.py](build.py) verifies the four source ZIPs and both LX modules. It keeps the 237,696-byte tifffile archive untouched and packs the serial h5netcdf/Pyfive reader, affine, attrs, typing_extensions, packaging.version and the two LX modules in a 218,772-byte dependency ZIP. Unneeded packaging submodules are excluded. Upstream licenses are retained. Each archive fits the 256 KiB per-file limit.

The gate defaults to `preflight`, `instances: 0`. The recorded run used the pinned historical v35 archive. The public recipe restores the same WASM, standard library, loader and shim; this is not a second run. A separately authorized run requires Node v24.24.0 and `--run --journal /new/durable/directory`. Never resubmit an unresolved start.

With host NumPy 2.3.5 and no h5py, h5pyd, imagecodecs or Rasterio installed, continue in the combined work directory:

```sh
PYTHONPATH=project.zip:dependencies.zip python3 -BP "$task/probe.py" | python3 -IB "$task/oracle.py"
PYTHONPATH=project.zip:dependencies.zip python3 -BP "$task/host_checks.py" < "$task/host.json"
```

This is an offline, single-schema workflow, **not** a Sites deployment. The 4,000-byte output cap applies to the combined envelope. The in-memory shape bound alone does not guarantee that every possible result fits.
