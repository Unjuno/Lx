# Align and reconcile two NetCDF4 files in LX

This bounded offline workflow runs genuine xarray 2026.9.0 with h5netcdf
1.8.3 / Pyfive 1.2.0 through the same ordinary LX project wrapper and
immutable scientific profile as the [weighted NetCDF job](../xarray-weighted-netcdf-job/README.md).
There is no custom endpoint or Linux dependency inside the guest. The independent
host verifier uses native libnetcdf. The live Site has not been updated.

Supply two flat signed Int32 NetCDF4 datasets (each at most 49,152 bytes),
with the same unit text (or none on either side), the requested two coordinate
names and one 2-D variable with signed Int32 `_FillValue`. Coordinate labels
must be unique on each axis and each source/union is bounded to 6×8.
Only the uncompressed and bounded gzip+shuffle paths are covered. Grouped
data, calendars, coordinate interpolation, scaling/packing and general HDF5
compatibility are not claimed.

```json
{"row":"station","column":"minute","variable":"flux"}
```

The output axes are the sorted union of the input coordinate labels, not
positional pairing. Each side retains a nullable Int32 value matrix and a
corresponding state matrix: `A` absent coordinate pair, `M` present pair
encoded as missing, `V` valid observation. On agreement, the combined value
is the common value. If only one is valid, use that value. If both are missing
or both disagree, return null. Conflicts are explicitly marked `X` and preserve
both values in the original side matrices. No conflict is silently averaged,
and equal Int32 observations are compared exactly rather than by tolerance.

For the pinned synthetic fixture, the two 3×3 files use misordered and
non-overlapping coordinate labels. The sorted union contains 16 cells:
one agreement, one conflict, four left-only, six right-only, and four
neither-valid. The conflict at station 10/minute 20 preserves 1 versus 99
and marks the combined result null. Independent native readback distinguishes
14 structurally absent and 4 explicitly missing cells across the two sides. Forty
additional host-only joins covered 1,210 cells; 19 invalid/edited inputs or results
were rejected.

## Recorded offline run

One pinned ordinary-wrapper guest completed successfully in 6.466 s, using
577,024,618 of 650,000,000 fuel without stderr or a trap. Independent libnetcdf
verified all 16 union cells, classification, conflict masking, and typed
nullable output. The [start](receipts/started.json) and
[terminal](receipts/terminal.json) are exact receipts of this single run.
Additional randomized host fixtures above were not guest runs.

## Reproduce or use your own files

1. Recover the existing scientific stdlib profile documented in the weighted
   NetCDF job; keep native binary, loader, wrapper, transfer script, and shim
   unchanged. The exact scientific stdlib SHA starts with `642e67f00260`.
2. Recreate the fixture files with
   `PYTHONPATH=../xarray-weighted-netcdf-job python3 make_inputs.py left.nc right.nc`
   (native libnetcdf.so.22 needed), or decode the reviewed Base64 text copies
   `left.nc.b64` and `right.nc.b64`. The gate pins the exact fixture bytes.
3. `python3 pack.py job.py left.nc right.nc request.json RUNTIME/project.zip`.
   This standard project bundle contains `job.py`, the request, and two
   bounded Base64 JSON envelopes. The genuine reader receives their decoded
   original NetCDF bytes; neither file has been converted to a table.
4. `python3 gate.py RUNTIME` performs zero-instance pin admission. A single
   deliberate offline fixture execution can be requested with `--run --journal NEW_PATH`
   on Node v24.24.0 at 96 MiB and 650M fuel. Never retry an unresolved start.
5. For a custom job, replace the input paths when packing and use entry module
   `job` with the same scientific runtime. The fixed-fixture admission
   intentionally rejects modified projects. The ordinary job emits typed
   JSON on stdout; verify a saved local result with
   `python3 verify_user.py LEFT RIGHT REQUEST RESULT`. Do not put private
   datasets into the public repository.
