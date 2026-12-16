# Duration-weighted CF observations with compressed NetCDF4 output

An ordinary offline LX job reads a native compressed CF NetCDF4 temperature
field through genuine xarray 2026.9.0 and h5netcdf 1.8.3/Pyfive 1.2.0.
It selects three station labels in caller order, validates and sorts stored
time coordinates, intersects irregular sample bounds with the requested
half-open windows, and weights by **actual covered seconds**, never by sample
count or window width. Packed signed Int16 `_FillValue=-32768` is masked
before applying the CF scale factor 0.25 and offset −40 °C.

The two windows in the synthetic request are `[5,50)` and `[50,110)`
seconds since 2020-01-01T00:00:00Z. The source is deliberately unsorted,
station labels are permuted, and a sample straddles the window boundary.
Gaps and missing values reduce coverage. Zero valid duration gives null
even at a zero threshold. Insufficient nonzero coverage also gives null,
but its actual duration is retained. At exactly the 50% minimum coverage,
a mean is admitted according to the precise integer comparison.

| Window | Station 77: sec / °C | Station 12: sec / °C | Station 41: sec / °C |
| --- | ---: | ---: | ---: |
| [5,50) | 0 / null | 45 / 280/3 | 45 / 305/3 |
| [50,110) | 40 / 505/8 | 45 / −10/9 | 20 / null |

## Genuine reads, bounded writer, independent validation

Input: one fixed-schema, little-endian, compressed NetCDF4 field with
`time`, `station`, `time_bounds` and `temperature` variables, at most
12 sample intervals and 6 stations; exactly three selected labels and
two sorted, nonoverlapping windows. Supported calendar is proleptic
Gregorian, fixed epoch and physical unit, no time extrapolation, no
overlapping source intervals, no unlimited dimensions, and no arbitrary
CF calendars, scale factors, unit conversions, or remote backends.

The actual result is **compressed NetCDF4**, not merely compressed JSON or
NetCDF3. It carries requested station IDs and window starts/bounds, Int32
`coverage_seconds`, and shuffled/DEFLATE Float64 `temperature_mean` with
an explicit CF fill value and ancillary coverage reference. The writer
uses a **fixed metadata schema** generated independently by native
netCDF-C and deliberately zeroed in every data and chunk slot. It fills
only the audited coordinates and coverage allocations, appends the
newly compressed calculated values, and fixes the existing chunk index
and superblock checksum. It is not a general h5netcdf, HDF5 or netCDF4-python
writer. Genuine xarray/h5netcdf/Pyfive reopens the complete output.

The independent verifier uses native Unidata libnetcdf-C, a standard-library
interval-intersection loop with exact Fraction arithmetic, and a direct
unshuffle of the actual compressed chunk. It checks both CF coordinates,
all durations and six Float64 values, actual compression/filter metadata,
and exact data bytes. Host variants add 16 cases (96 output cells), exact
threshold equality and fully uncovered windows, and 10 invalid/edited
cases. These are not extra WASI executions.

## Recorded offline result

One pinned ordinary-wrapper guest ran in 5.178 seconds, exit 0 without
trap or stderr, using 579,650,993 of 650,000,000 fuel. The original
[start](receipts/started.json) and [terminal](receipts/terminal.json)
are preserved. A separate native readback of those exact saved bytes
verified all six cells and coordinate/coverage fields without rerunning LX.
The 2,715-byte stdout is byte-identical to host and restores the complete
12,729-byte NetCDF4 file, SHA-256
`fa75d8ea515d5613eed051ceb11e675259a8e3b7a5fdabae98c7b9263fac7472`.

## Offline reproduction and recovery

1. Use the already rebuilt xarray scientific runtime as in the
   [weighted NetCDF workflow](../xarray-weighted-netcdf-job/README.md).
   The exact stdlib SHA-256 is `642e67f0…`, with original metered WASM
   `b8a646b5…` and ordinary wrapper/loader. [runtime_recipe.py](runtime_recipe.py)
   can reconstruct that exact combined ZIP from the prior pandas stdlib,
   original verified h5netcdf/Pyfive and dependency archives, the pinned
   wasi-python donor, and the previous `ordinary_pack.py` helper.
2. Build native synthetic input and the raw marker template:
   ```sh
   python3 -B native_nc.py input.nc source
   python3 -B native_nc.py output-template.nc template
   python3 -B schema.py output-template.nc | cmp schema.json -
   ```
   Requires the pinned native libnetcdf.so.22 layout to reproduce the marker
   template exactly. The exact input is also available as text
   `base64 -d input.nc.b64 > input.nc`; `schema.json` contains only the
   zeroed schema and audited offsets.
3. `python3 pack.py job.py input.nc request.json schema.json RUNTIME/project.zip`,
   then `python3 gate.py RUNTIME` to check pinned inputs without starting
   a guest. A deliberate single offline fixture run only with known slot
   and terminal conditions requires Node v24.24.0 and
   `--run --journal FRESH_PATH`. No replay of an unresolved start. Same
   40 MiB initial / 96 MiB maximum memory, 650M fuel, 4000/2000-byte stdout/stderr.
4. Read the exact original output without starting a guest:
   ```sh
   python3 -B -c 'import json; print(json.load(open("receipts/terminal.json"))["stdout"], end="")' \
     | python3 -B oracle.py input.nc request.json schema.json new-means.nc
   ```
   Omit the final path for verification-only. The returned Base64/zlib
   envelope contains the complete compressed NetCDF4 bytes. Use the same
   bounded packer with your own compatible data and entry module `job`;
   the original fixture admission deliberately rejects other hashes. No
   changes were made to Sites.
