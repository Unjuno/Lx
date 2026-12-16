# NetCDF4 grids of different sizes: encoder and host controls

**For the measured WASI job, see [NetCDF4 → GeoTIFF → NetCDF4](bridge/README.md).** The three grids below are host-side checks of the encoder used by that combined job. They have no separate guest result.

An LX sensor grid can now **change both shape and compressed length**. [The previous proof](../h5netcdf-calibration/) required a 3 × 4 input and a replacement chunk of exactly the same length. The encoder accepts any 1–64 × 1–64 rectangular list of signed 32-bit integers and encodes it in the same NetCDF4 schema, rereads it through `h5netcdf.File` with the Pyfive backend, sums rectangular blocks in NumPy Int64, and emits another NetCDF4 file. The final row and column may be partial blocks. Overflow of a signed Int32 output is rejected, not wrapped.

| Grid → output | Block size | Sum conserved | Input → output compressed bytes |
| --- | --- | ---: | ---: |
| Historical 3 × 4 → 2 × 2 | 2 × 2 | 66 | 23 → 14 |
| Signed 5 × 7 → 3 × 3 | 2 × 3 | −525 | 59 → 25 |
| Both Int32 extrema, 1 × 5 → 1 × 3 | 1 × 2 | 4 | 23 → 16 |

The first output is `[[10,18],[17,21]]`. The last row contains sums of just the remaining cells. The third output is `[[-1,-2,7]]`. In a separate refusal case, combining 2,147,483,647 with 1 would overflow.

## What ran and what did not

[probe.py](probe.py) contains the LX encoder. It uses one **fixed metadata layout**, recovered by [schema.py](schema.py) from the earlier published synthetic fixture with all payload data, shape fields, variable lengths and affected checksums removed. It writes the current and maximum dimensions, scale names, hidden byte counts, chunk layout, B-tree keys and file length, recalculates six HDF5 metadata checksums, and shuffles and compresses the supplied samples with DEFLATE level 4. The checksum implementation follows Bob Jenkins' lookup3 as used by [HDF5](https://github.com/HDFGroup/hdf5/blob/7bf340440909d468dbb3cf41f0ea0d87f5050cea/src/H5checksum.c). No HDF5 C code is linked.

The file always has one signed Int32 variable `a(x,y)`, one chunk, the two named dimensions and no unlimited axes. **Not a general NetCDF writer**, arbitrary-file validator, h5py or netCDF4-python port. h5netcdf and Pyfive read; the LX routine writes. Tests must distinguish a host run from an offline WASI run, and neither is a deployment. The output envelope has a 4,000-byte limit, so larger valid files may need a separate binary transport.

## Evidence

- [Unidata netCDF-C 4.9.3](native_reference.py) independently bins the input cells by index and generates reference files. It shares neither LX's writer nor the aggregation loop. The [pinned references](native-reference.json) include file sizes, SHA-256 and every output cell.
- [oracle.py](oracle.py) uses only the Python standard library. It checks the HDF5 chunk key, sizes, shape, filter mask, both digests against the native references, manually unshuffles the output and compares all 16 resulting integers. [111 negative controls](mutation_check.py) include altered metadata and chunks with recomputed outer digests.
- [Host-only checks](host-checks.json) compared 49 additional pseudorandom shapes, 14,278 sample values and 486,863 file bytes to the independent native writer. Each was then read through h5netcdf + Pyfive. All 19 invalid inputs or overflows were rejected. These are **not** 49 WASI tests.

## Reproduction

Use the existing [public rebuild steps](../h5netcdf-calibration/#rebuild-from-public-sources) through creation of `project.zip`, `dependencies.zip`. Their SHA-256 pins and source licenses have not changed. Continue from that temporary work directory, with `repo` pointing to your checkout:

```sh
set -eu
task="$repo/docs/lx-offline/netcdf4-grid"
python3 -IB "$task/schema.py" "$repo/docs/lx-offline/h5netcdf-calibration/fixtures.zlib-b64.json"
```

The schema hash should be `1368ee205611b85780029fc77a41cf7b0034b242bb38f506f619da2724e9a957`. Byte-level comparison depends on the pinned native HDF5 layout and zlib version; another setup can encode equivalent arrays differently.

### Run on the host, not in a guest

Use Python 3.12.16, zlib 1.4 and NumPy 2.3.5 without h5py or h5pyd. Only the final two optional checks require `libnetcdf.so.22`.

```sh
PYTHONPATH=project.zip:dependencies.zip python3 -BP "$task/probe.py" | python3 -IB "$task/oracle.py"
PYTHONPATH=project.zip:dependencies.zip python3 -BP - "$task/probe.py" <<'PY'
import runpy, sys
lx = runpy.run_path(sys.argv[1])
result = lx["coarsen"]([[1, 2, 3], [4, 5, 6]], 2, 2)
print(result["shape"], result["total"], result["maximum"])  # [1, 2] 21 12
PY
python3 -IB "$task/native_reference.py"
PYTHONPATH=project.zip:dependencies.zip python3 -BP "$task/host_checks.py"
```

Recover complete NetCDF4 files from [host.json](host.json) without any external packages:

```sh
cd "$task"
python3 -IB oracle.py < host.json
python3 -IB mutation_check.py < host.json
python3 -IB - "$work" <<'PY'
from pathlib import Path
import json, runpy, sys
files = runpy.run_path("oracle.py")["outputs"](json.loads(Path("host.json").read_bytes()))
for index, payload in enumerate(files):
    with (Path(sys.argv[1]) / f"coarse-{index}.nc").open("xb") as dst:
        dst.write(payload)
PY
```
