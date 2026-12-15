# Saved typed XLSX to offline LX analysis

This handoff reuses the [tracked workbook envelope](../expected-workbook.xlsx.b64).
The [original writer verification](../verify_prior_wasi.mjs) compared its real guest
output with the decoded workbook **byte for byte** before recording its
[receipt](../wasi-acceptance-final.json). Recovery here only decodes that retained
envelope; it does not execute the writer or regenerate a substitute.

| Evidence | Identity |
| --- | --- |
| Saved XLSX | 3,080 B; `ad3a9979ca81bff1a8c28a4b8a3a3a5a91a13185dd34a34d15d43911061fd7fc` |
| Tracked Base64 with newline | `ab571fe867bafd66fcda45d0ae01ebfd145209199d107a18481e482e4a643078` |
| Both archived WASM profiles | `ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f` |
| Producer stdlib (openpyxl 3.1.5 / et_xmlfile 2.0.0) | `c49f9af89766a5d5a7705414110f8cba8f1262df83ccc333a0bc8ed0d8f8221b` |
| Consumer stdlib (NumPy 2.5.4, standard-library XML reader) | `6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276` |
| [Saved consumer receipt](receipt.json) | `58420d8b55398fb481837fe013c9d2e2b077bbcac966b3b9983640b30f105b05` |

The consumer verified all 12 cells (4 strings, 8 integers), including
`Sheet!A1="LX"`, `Sheet!B1=42`, and the `Results` sample and gradient
columns `[1,2,3]` and `[2,4,6]`. The exact linear fit was intercept 0,
slope 2, residual sum of squares 0, matching an independent rational calculation.
The recorded local consumer used 136,587,415 fuel and returned a 458-byte
receipt payload with SHA `49cf288ea45ca0a016e145195c2239a56b205bfbd8ff2ac77e6e951f3f7f89e6`.

## Verify without running either guest

From this directory in a checkout:

```sh
python3 -B verify_saved_handoff.py
node replay_consumer.mjs "$ARCHIVE" --verify-only
```

The first command uses only tracked files and the Python standard library.
Both commands reconstruct the historically executed consumer source by restoring
one final blank line to the tracked source, then verify the original source SHA.
The second additionally verifies the existing archived LX Wasm, stdlib and
shim at `$ARCHIVE`. Those archived runtime assets are prerequisites, not
included again in this directory or downloaded by either script.

An intentional **new offline consumer-only** check is optional:
`node replay_consumer.mjs "$ARCHIVE" --run-consumer "$EMPTY_PRIVATE_DIR"`,
on a POSIX host with a dedicated existing empty mode-700 directory. It records a reservation
before invocation. Preserve that directory if the run is interrupted; do not
create another to bypass an uncertain attempt. The writer is never invoked.

## Bounds

One exact, two-sheet, six-part scalar OOXML XLSX only. Base64 is a lossless
carrier (4,108 bytes in a read-only slot, not a new spreadsheet format).
No formulas, styles, rich/shared strings, macros, merged cells, arbitrary
workbooks, hosted transfers or production approval. The recorded archive
caps were 96 MiB of WASM memory and 650 million fuel units.
