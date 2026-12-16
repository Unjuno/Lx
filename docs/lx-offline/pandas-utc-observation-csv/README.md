# Summarize bounded sensor-observation CSVs by UTC hour in LX

The ordinary LX project uses genuine pandas 3.1.0 and its C CSV parser, from
the existing verified LX profile. The visible columns and output are
data-only. This is not a workbook, arbitrary CSV dialect, or general pandas
compatibility claim.

```csv
timestamp,sensor,value_milli,verified
2026-12-16T00:00:00Z,S1,-250,
2026-12-16T00:59:59Z,S1,1250,true
2026-12-16T01:00:00Z,S2,,false
```

- ASCII CSV, 1–64 observations, at most 8,192 bytes, exact header/column order.
  CSV quoting is allowed for valid fields. No invalid dates, timezone offsets,
  leap seconds, formulas, implicit indexes, or extra columns are accepted.
- Timestamp format is `YYYY-MM-DDTHH:MM:SSZ` (years 2000–2099), grouped by
  the left-inclusive UTC hour and sensor, sorted by hour then sensor.
  Up to 16 observed groups; absent groups are not invented. Duplicate
  observations count as separate rows.
- Sensor names begin with an ASCII letter and contain at most 12 ASCII
  letters, digits or hyphens. The signed Int64 reading is between
  −1,000,000 and +1,000,000 milli-units. An empty reading is missing, not zero.
  The verification flag is nullable Boolean: `true`, `false`, or empty.
- Counts distinguish valid and missing readings, and true, false, or
  unknown flags. Sum/minimum/maximum are typed nullable integers; means
  are nullable Float64. An all-missing group has zero valid observations
  and null numeric summaries. A true zero remains an integer zero
  (floating mean 0.0). The input SHA-256 is included.

The fixture contains 12 observations and 5 groups across a UTC midnight,
including one real zero group and two all-missing groups. The two nontrivial
hourly means are exactly 1000/3 milli-units before Float64 serialization.
The independent oracle uses standard-library CSV parsing, calendar conversion
and Fraction arithmetic; it does not import pandas or NumPy. Host-only
checks exercise 32 generated files, 1,144 observations, 413 groups, leap-day
and New-Year boundaries, and 27 invalid-input or edited-output refusals.

## Recorded offline result

The exact ordinary-wrapper guest ran once in 3.982 s, exit 0, empty stderr
and no trap. Metered fuel was 316,762,689 of the 650,000,000 ceiling.
The independent oracle verified the typed 12-row, five-group result; its
serialized JSON also matches the host reference. Exact receipts are
[start](receipts/started.json) and [terminal](receipts/terminal.json).
The larger host test suite was not run under WASI.

## Offline setup and use

Recover the fixed scientific runtime from
[the xarray profile's public reproduction instructions](../xarray-labeled-netcdf/README.md#reproduce-this-candidate-from-github-without-starting-a-guest)
through the pandas optional-mmap step. This job uses its `mmap-runtime`
`python315.zip` SHA-256 `f70662709806968cf17f65d877165959ad9269e11d9bbd4f35ba38221d1880b5`.
The exact previously archived v50/v35 files can also rebuild that profile using
`recover_runtime.py` with the prior published `build.py` and
`mmap_bridge.py` on the import path, the official pinned PyPI wheel, then
running the prior `mmap_bridge.py` with the official pandas sdist and zstd
patch as in the linked instructions. The archived builder prints the
unpatched source stdlib ZIP path. Copy the same verified metered binary,
shim, and loader, and the unchanged `project-bundle.mjs` and
`transfer-session.mjs` from LX commit
`3eea6dee5d160a59a7aaeb3d067c02e93287806f`. The gate pins every runtime file.
The NetCDF project and dependency mounts are not used.

```sh
python3 pack.py job.py observations.csv RUNTIME/project.zip
python3 gate.py RUNTIME
```

The second command is admission only (zero guest executions). A deliberate
offline recreation adds `--run --journal FRESH_PATH` on Node v24.24.0,
with 40 MiB initial/96 MiB maximum memory, 650M fuel, and existing output
ceilings. Never replay an unresolved start.

For a different CSV, package it the same way and use ordinary entry module
`job` with this pinned offline runtime; the fixed fixture gate deliberately
does not admit changed bytes. Verify a saved JSON result independently with
`python3 oracle.py YOUR_INPUT.csv < RESULT.json`. No memory-mapped or
parallel CSV path is enabled. This workflow does not change the live Site.
