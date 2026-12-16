# Reconcile two exact UTC sensor-observation tables in LX

Read two data-only CSVs with genuine pandas 3.1.0's C parser and perform
an outer, validated one-to-one merge on **(UTC timestamp, sensor)**.
This uses the ordinary LX project wrapper and the existing fixed
[pandas CSV job profile](../pandas-utc-observation-csv/README.md).

- Each input uses the same exact `timestamp,sensor,value_milli,verified`
  header, ASCII CSV bounds (8,192 bytes, 1–64 rows), Int64 measurements
  in −1,000,000 to +1,000,000 milli-units, and nullable Boolean flags.
- UTC timestamps are second-resolution Z timestamps in 2000–2099. Different
  sensors at the same instant are separate keys; adjacent seconds are not
  approximate matches. There is no rounding, timezone conversion, nearest
  neighbor, carry-forward, or imputation.
- Duplicate keys are rejected **within either input** before the one-to-one
  merge, rather than expanding rows. A successful union has at most 16 keys,
  sorted by timestamp then sensor. An absent source row is distinguished
  from a present row whose fields are null by the `presence` column.
- Each field preserves both original source values. If exactly one is
  present, keep it; if both are equal, keep that value; if both disagree
  or both are missing, report null and the separate field status. A reading
  conflict cannot erase valid quality evidence, or vice versa. Integer zero
  and Boolean false are not treated as missing. No values are averaged.
- Output includes ordered field names and types, source counts and hashes,
  the typed reconciled rows, and independent per-field discrepancy counts.

The fixture's 7+7 observations yield 9 union keys: 5 shared, 2 unique to
each input. The 23:59:58 and 23:59:59 observations do not match. At midnight,
S1's consistent reading zero is kept despite its true/false disagreement;
S2's 100 vs −100 reading is retained on the two sides and null in the combined
column, while its right-hand true verification still survives. A shared key
with both observations null is distinguishable from a missing source row.

[Host tests](host.json) verified 64 varied joins (776 union keys, 258 shared)
and 19 invalid-input or tampered-output refusals. The independent oracle
uses standard-library CSV and UTC datetime parsing plus a direct dictionary
union, not pandas. These randomized tests are host-only.

## Recorded offline comparison

The exact normal-wrapper guest ran once and passed, exit 0 without trap or
stderr, in 6.350 s and 317,589,813 of the 650,000,000 fuel ceiling.
Independent verification checked the typed state of all 9 keys and both
conflicts. The full JSON matches the host baseline. The original
[start](receipts/started.json) and [terminal](receipts/terminal.json)
are included; the larger host fixtures are not guest runs.

## Offline reproduction and real inputs

Recover the pinned runtime described in the pandas CSV profile. Reuse the
unchanged native WASM, mmap-optional stdlib `f7066270…`, loader and shim,
plus the exact `project-bundle.mjs` and `transfer-session.mjs`.
No dependency ZIP is mounted. Then:

```sh
python3 pack.py job.py left.csv right.csv RUNTIME/project.zip
python3 gate.py RUNTIME
```

Admission always checks fixed input hashes and starts zero guests. A deliberate
offline fixture run requires Node v24.24.0 plus `--run --journal FRESH_PATH`.
The existing 40 MiB initial / 96 MiB max memory, 650M fuel, and 4000/2000-byte
stdout/stderr ceilings remain unchanged. Never retry an unresolved start.

For your own bounded CSVs, package them the same way, retaining standard entry
module `job` and using this offline scientific profile. The fixed fixture gate
intentionally rejects a different project hash. Verify the saved result
independently with `python3 oracle.py LEFT.csv RIGHT.csv < RESULT.json`.
Do not commit private observations. This adds no live Site changes and
does not claim arbitrary spreadsheet, CSV, or pandas compatibility.
