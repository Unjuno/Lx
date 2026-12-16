# Reconcile observation tables before interval summaries

This ordinary LX job combines two data-only CSVs using genuine pandas 3.1.0
on the same [pinned pandas profile](../pandas-utc-observation-csv/README.md).
It joins exact UTC second + sensor keys **before** placing reconciled
observations within the requested interval grid. Two readings a second
apart can land in the same interval, but they never become a matched pair.

```json
{"start":"2026-12-15T23:50:00Z","stop":"2026-12-16T00:15:00Z","seconds":300,"sensors":["S2","S1"]}
```

## Contract

- Width must be 60, 300, 900 or 3600 seconds. Start and stop are epoch-aligned
  UTC Z timestamps, with a positive `[start, stop)` range. Each interval is
  left-closed/right-open. Output is ordered by time then sensor. One to four
  unique sensor labels are allowed, with at most 16 interval×sensor rows.
- Inputs use the prior
  [exact-key CSV join schema](../pandas-utc-observation-join/README.md).
  Each source can contain up to 64 observations and 8,192 bytes, or a
  header-only CSV when that source has no observations. A duplicate key
  within a source, observation at the exclusive stop, or unrequested sensor
  fails instead of being silently filtered. No timezone conversion,
  smoothing, nearest match, as-of carry, or artificial zero is applied.
- Each row reports source coverage (`none`, `left_only`, `right_only`, or
  `both`), source counts, exact pair count, and valid measurements on each
  side. Matching values are counted once. For conflicting numeric values,
  the combined value is excluded and the separate count is incremented;
  Boolean conflicts are independent from numeric conflicts. True, false,
  unknown quality and conflict are tracked separately.
- A no-observation interval has zero counts and a null total and mean.
  An observed interval without a usable value has a nonzero observation
  count and also a null total and mean. A measured zero remains zero.
  Totals are nullable Int64, and means are nullable Float64. Interval-row
  shape and field types are included in the JSON.

The fixture covers 10 requested grid cells and 14 raw observations, yielding
4 exact pairs, 10 distinct observed timestamp/sensor keys, 4 entirely empty
interval cells, and 1 observed cell without a usable value. It has one numeric
conflict and one Boolean conflict. In the 00:10 S2 interval both sources have
a reading, yet there are zero exact pairs because the readings are 30 seconds
apart; the sum and mean of the two actual readings are 2100 and 1050 milli-units.
The 23:55 S1 interval puts the first second of that interval in the new bin
rather than the previous one. Two zero totals remain real zeros.

The independent standard-library calendar/CSV/dictionary/Fraction oracle
also checked 48 generated host cases (411 interval rows, 72 empty),
including empty tables, UTC midnight/year/leap-day boundaries, four widths,
and 22 invalid-input or tampered-result refusals. The host suite is not
evidence of separate guest runs.

## Recorded offline guest

One exact normal-wrapper guest passed in 3.456 s, exit 0 without trap or
stderr, consuming 319,533,034 of 650,000,000 fuel. The independent verifier
checked all ten interval/sensor rows; complete typed JSON matched the
host baseline. The [start](receipts/started.json) and
[terminal](receipts/terminal.json) are the original records of that one
guest and not estimates or host executions.

## Reproduce offline

1. Recover the unchanged `f7066270…` pandas stdlib, native WASM, loader, shim,
   and ordinary project wrapper documented in the pandas CSV profile.
   There is no dependency mount.
2. Copy the exact [ordinary pandas join job source](../pandas-utc-observation-join/job.py)
   as `support.py`. The packer pins its SHA-256 and reuses its original
   bounded CSV parser and field reconciliation, not a replacement dataframe.
3. `python3 pack.py job.py support.py left.csv right.csv request.json RUNTIME/project.zip`
   and then `python3 gate.py RUNTIME`. The latter is pin admission with
   zero guest starts. Deliberate offline replay of the fully completed
   fixture requires Node v24.24.0 and `--run --journal FRESH_PATH`.
   Never retry an unresolved start. Existing caps are 40 MiB initial /
   96 MiB maximum memory, 650M fuel, and 4000/2000 bytes stdout/stderr.
4. For your own bounded inputs, use their local paths in the packer, keeping
   standard entry module `job` and the pinned scientific profile. The
   fixed-fixture gate deliberately rejects changed project hashes.
   The independent verifier accepts
   `python3 oracle.py LEFT.csv RIGHT.csv REQUEST.json < RESULT.json`.

No arbitrary pandas or CSV compatibility is claimed. The live Site has
not been changed.
