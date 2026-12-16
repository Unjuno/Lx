# Compressed NetCDF4: calibrate and recover a signed grid

This is a **bounded, same-format** port of the [engineering-v1 NetCDF case](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L77-L86). It reads actual HDF5-backed NetCDF4 bytes using `h5netcdf.File(..., backend="pyfive")`, applies a two-parameter sensor calibration with NumPy and returns two complete, independently readable NetCDF4 files. The operation did not call Linux, h5py, netCDF4-python or a network service in the guest.

| Input | Input sum | Calibration | Output sum | Compressed chunk | Output file |
| --- | ---: | --- | ---: | ---: | ---: |
| Legacy schema, signed Int32 0…11 | 66 | 2a + 1 | 144 | 23 bytes | 8,783 bytes |
| Positive and negative values | −5 | 2a + 1 | 2 | 29 bytes | 8,789 bytes |

Both real HDF5 files have variable `a`, dimensions `x, y` (3 × 4), shuffle followed by DEFLATE level 4 and filter mask zero. These are [regenerated Unidata 4.9.3 fixtures](https://github.com/Unjuno/Lx/tree/4dc75da89dade6f1db636a8d52b55b6fcc14a08a/sites/l1/offline-expansion/netcdf4), not the old transient Linux file. Every input is pinned by size and SHA-256.

## What actually wrote the files?

Pyfive only reads. A small [LX routine](probe.py) widens the input to Int64, calculates the calibrated field, checks Int32 bounds, shuffles the four little-endian byte lanes and compresses them. It accepts only the two verified template layouts and replaces only the final payload when its compressed size exactly matches the original. All 8,760 preceding bytes, including HDF5 metadata, remain unchanged. A changed chunk size is refused, not padded or silently converted.

The guest rereads each file with the real h5netcdf/Pyfive APIs. It verifies the complete array, a strided slice, shape, named dimensions, type and filters. Invalid controls: no compression, truncated input, different replacement size. This is **not** a general NetCDF writer, a netCDF4-python or h5py port, an arbitrary-file parser, or a Site deployment.

## Evidence and recovery

[One offline WASI start](receipts/started.json) → [terminal](receipts/terminal.json). Exit 0, no stderr, 231,592,985 of 650,000,000 fuel, 2.6655 seconds including Node startup. Linear memory was limited to 96 MiB (40 MiB initial, not measured peak). The 2,511-byte stdout matches the [host result](host.json) byte for byte, SHA-256 `e7b4760f6115a89ad422c5e87746fe2c876f4ad0782a7615282aed60607dfdf6`.

- [oracle.py](oracle.py) reads each B-tree chunk key and reconstructs all 48 input/output integers using only the standard library. [80 negative cases](mutation_check.py) rejected field omissions, changed headers, indexes, and corrupted compressed payloads.
- [native_verify.py](native_verify.py) independently opened the actual returned files using Unidata netCDF-C 4.9.3 on the **host only**, after the guest terminated. [Readback](native-readback.json) includes all values and filter settings. This extra check is not a runtime dependency.

From this directory, recover and check the saved files without starting another guest:

```sh
set -eu
work=$(mktemp -d)
python3 -IB -c 'import json;print(json.load(open("receipts/terminal.json"))["stdout"],end="")' > "$work/grid.json"
cmp host.json "$work/grid.json"
python3 -IB oracle.py < "$work/grid.json"
python3 -IB mutation_check.py < "$work/grid.json"
python3 -IB - "$work" <<'PY'
from pathlib import Path
import json, runpy, sys
dest = Path(sys.argv[1])
data = json.loads((dest / "grid.json").read_bytes())
for i, blob in enumerate(runpy.run_path("oracle.py")["outputs"](data), 1):
    with (dest / f"calibrated-{i}.nc").open("xb") as out:
        out.write(blob)
PY
# Optional: independent native reader on a host with libnetcdf.so.22
python3 -IB native_verify.py < "$work/grid.json"
```

## Rebuild from public sources

Use Python 3.12.16 with zlib 1.4 for byte-identical archives. From the LX checkout root:

```sh
set -eu
repo="$PWD"
work=$(mktemp -d)
task="$repo/docs/lx-offline/h5netcdf-calibration"
git clone --depth 1 --branch v1.8.3 https://github.com/h5netcdf/h5netcdf.git "$work/h5netcdf"
git clone --depth 1 --branch v1.2.0 https://github.com/NCAS-CMS/pyfive.git "$work/pyfive"
test "$(git -C "$work/h5netcdf" rev-parse HEAD)" = 8914c0abcb87b02c27c0e08e8db5f9a036f91820
test "$(git -C "$work/pyfive" rev-parse HEAD)" = 52a28c2909c1d77806fe8021acc888e370de8d9d
python3 -m pip download --no-deps --only-binary=:all: -d "$work" packaging==26.3 typing_extensions==4.15.0
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile meshio
cd "$work"
python3 -IB "$task/build.py" h5netcdf pyfive packaging-26.3-py3-none-any.whl typing_extensions-4.15.0-py3-none-any.whl
python3 -IB "$task/gate.py" --runtime "$work/runtime" --project-zip project.zip --dependencies-zip dependencies.zip
```

[build.py](build.py) checks [24 Git blobs](git-sources.json) and both wheel hashes. It keeps upstream licenses, copies h5netcdf source unchanged, and defers only Pyfive's optional remote/parallel imports to their call sites. It uses release-tag version metadata for the source archives, not a republished or installed wheel. The guest verifies both package origins. For a host comparison, use Python 3.12 with NumPy 2.3.5 but without h5py or h5pyd:

```sh
PYTHONPATH=project.zip:dependencies.zip python3 -BP "$task/probe.py" | python3 -IB "$task/oracle.py"
```

Expect `preflight` with `instances: 0` from the gate. The original recorded guest used the legacy hash-pinned v35 archive; the public recipe reconstructs the same ABI, loader and shim bytes, not a second execution. Use Node v24.24.0 for any separately authorized fresh job, with `--run --journal /path/to/new/durable/directory`. Never retry an unresolved job, even under a different journal path.

SHA-256: start `cb8ce0c873e9efc978ae40bb71128164daa6d559e7ef4d45fece4c95d08bb4d1`, terminal `3f4cba087944111dc6b5da9ea09caf754ccf7c181fbf6ffd17ec594b00321eba`.
