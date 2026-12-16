# Export exact reconciled observations as a typed Excel workbook

A single ordinary offline LX job uses genuine pandas 3.1.0 to reconcile
two bounded data-only sensor CSVs and genuine openpyxl 3.1.5 / et_xmlfile
2.0.0 to produce a fresh `.xlsx`. It reopens the complete workbook in a new
read-only parser. Separately, the native host verifier independently
parses ZIP and OOXML with only the Python standard library, recomputes
the exact-key reconciliation, and compares every expected cell and type.

The export is one readable, filterable `Reconciled` sheet with a frozen
header. UTC timestamps keep their exact Z text (no timezone-dependent
Excel date serial conversion). Integer zero and native Boolean FALSE stay
separate from blank cells; there are no formulas, hyperlinks or external
links. The exact input join preserves both sides of conflicts and marks the
combined field blank, with a separate conflict status. A missing source
row is distinguished from an observed row whose values are null. One
field's conflict does not erase the other field.

The original [pandas merge constraints](../pandas-utc-observation-join/README.md)
are unchanged: one-to-one on exact UTC second + ASCII sensor label, up
to 16 union keys, nullable integer measurements and Boolean quality,
no date coercion, nearest match, interpolated value, or duplicate key.
Each CSV is at most 8192 bytes; both files are ordinary project inputs.

## Recorded execution and readback

One pinned normal-wrapper guest exited 0 in 3.319 seconds, with empty stderr,
no trap, and **413,971,348 / 650,000,000** metered fuel. The guest's own fresh
read-only openpyxl reopening succeeded before it emitted stdout. The immutable
[guest terminal](receipts/terminal.json) nonetheless records `verified:false`
because the separate host verifier subprocess used isolated Python mode and
could not import the staged sibling module. That original receipt and the
[matched start](receipts/started.json) are preserved unchanged.

Without a second guest, [verify_receipt.py](verify_receipt.py) loads the exact
already-completed stdout using an explicit checked repository import path,
confirms every original oracle/input pin and the start link, and independently
verifies all worksheet data. The result is separately logged in
[independent-readback.json](independent-readback.json). It recovered a
22,648-byte complete XLSX (SHA-256
`47ed1f9ba47d6e096a7f121708f63c44af74eb8c4b43f300fd76b6020b2a52c5`).
The 1,409-byte stdout fits the original cap; the workbook bytes also match
the separately written host reference.

## Recover the exact guest workbook

The normal LX result cap is still 4000 bytes. The job returns a lossless
Base64/zlib envelope using a fixed 19,271-byte **static no-row template**
as the compression dictionary. It contains no CSV observations or result
rows. This is not a CSV, sheet XML fragment, or recreation from a fit.
The recovered bytes are the exact complete workbook that was produced
and reopened in the guest, verified by the workbook SHA-256.

```sh
# From this directory with the original start and terminal:
python3 -IB verify_receipt.py ./reconciled.xlsx
```

The final argument must name a new file. Omitting it verifies without
writing. The independent verifier uses the included, unmodified [original join verifier](join_oracle.py). It requires no Excel
application, not even openpyxl. This is not native Microsoft Excel UI
certification, chart/formatting parity, multi-sheet import, or arbitrary
Office-file support.

## Rebuild offline / supply your own bounded CSVs

1. Restore the unchanged previously verified pandas profile as in
   [the CSV workflow](../pandas-utc-observation-csv/README.md), including
   metered native WASM `b8a646b5…`, loader, shim and normal project wrapper.
   Take the exact mmap-optional scientific stdlib `f7066270…`.
2. Download the official wheels [openpyxl 3.1.5](https://pypi.org/project/openpyxl/3.1.5/)
   and [et_xmlfile 2.0.0](https://pypi.org/project/et-xmlfile/2.0.0/).
   Copy the [published wheel checker](../openpyxl-calibration/build.py) to
   `excel_package.py`. Run
   `python3 overlay.py BASE_PYTHON315.zip openpyxl-3.1.5.whl et_xmlfile-2.0.0.whl RUNTIME/python315.zip`.
   The installer checks official SHA and wheel RECORDs, preserves the
   prior stdlib members byte for byte and adds unchanged upstream code plus
   notices (see [overlay manifest](package-overlay.json)). It does not
   install the wheels or exercise the network in the guest.
3. Copy the exact [prior join module](../pandas-utc-observation-join/job.py)
   to `support.py`. Then
   `python3 pack.py job.py support.py left.csv right.csv dictionary.txt RUNTIME/project.zip`.
   The standard entry module is `job` with no extra dependencies mounted.
   The fixture gate intentionally rejects modified project hashes; the same
   profile can pack your own data-only CSVs for normal offline job use.
4. `python3 gate.py RUNTIME` checks the exact bundle without starting a
   guest. Any deliberate single fixture replay after a known terminal
   requires Node v24.24.0 and `--run --journal FRESH_PATH`. Do not replay
   an unresolved start. Existing caps remain 40 MiB initial/96 MiB maximum
   memory, 650M fuel and 4000/2000 bytes stdout/stderr.

The checked synthetic pair covers 9 reconciled rows and 110 workbook cell
positions, including 9 UTC text timestamps, 14 native integers (3 zeros),
15 Boolean cells (5 FALSE), 25 blank cells, and both independent conflict types.
A separate host-only series corresponds to 24 more workbooks, 329 rows,
3,009 populated cells, maximum envelope 1,806 bytes, and 9 rehashed/type
mutation refusals. No live Site configuration was changed.
