# Legacy scalar XLSX and scientific samples: offline replay

Read the prior LX workbook layout from one mounted input, compute from a second
input, then recover a new XLSX without writing a guest temporary file:

* `Sheet!A1` remains the string `LX`; `Sheet!B1` remains the integer `42`.
* From the original sample bytes `{"x":[1,2,3]}`, `Results` contains the integer
  sum `6`, the three input values, and the gradient `[2,4,6]` of the sum of
  squares. Here the derivative is computed directly as `2*x`, not by JAX.
* A separately compressed malformed workbook (4,814 bytes, below the 8 KiB
  guard) is rejected as `exactly one worksheet data block`, not as too large.

## Provenance and limits

This example composes two verified old fixtures. The [native-local XLSX
qualification](../../../../recovery/library-compat/verify_native_release.py)
used openpyxl 3.1.5 and et-xmlfile 2.0.0 for the original two cells.
`legacy-sheet.xlsx.b64` regenerates those cells with the same versions, not
the original 4,836-byte archive. The exact second input and reference operations
are from [the old CPU release](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/verify_cpu_release.py).
The pinned old [wheel identities](../../../../recovery/library-compat/extended-wheel-lock.json)
are not wheel files newly installed here. The test projects exact package
bytecode from a previously recovered stdlib ZIP and checks that it matches the
fixed source archive, both versions, and all original base entries.

The result is standard scalar OOXML created directly in memory, readable back
by openpyxl. Ordinary openpyxl workbook saving uses a temporary worksheet file
even when the final file is a BytesIO, which the archived runner does not
permit. The verified input is one old-layout sheet with two unstyled scalar
cells; the result preserves their text and integer values and adds a scientific
results sheet. Styles, formulas, rich/shared strings, merged cells, macros,
images, external links, arbitrary XLSX workbooks and the generic openpyxl
write API are not supported. The small compressed stdout envelope is not a
claim about hosted named binary export, persistent storage, or v71 behavior.

## Reproduce offline

Use the existing archive root containing `l1-numpy-metered.wasm`,
`python315-l1.zip`, `host/wasi_python/artifacts/python-stdlib.zip` and
`shim-candidate/` (the same saved artifacts used by the other offline fixtures).
With Python and Node available, make a fresh *local* copy of this directory:

```sh
python3 -B test_wasi_xlsx_workflow.py  # host verification: openpyxl 3.1.5
python3 -B prepare_xlsx_projection.py "$ARCHIVE" wasi-test-stdlib.zip > projection.actual.json
cmp projection.json projection.actual.json
node verify_prior_wasi.mjs "$ARCHIVE" . --verify-only
node verify_prior_wasi.mjs "$ARCHIVE" .
```

The runner pins the base WASM, shim, projection, fixture inputs and expected
bytes before opening the guest. It reports a successful launch only when the
typed workbook's full recovered bytes match, and the in-guest negative test
rejects at the expected structural check. The output file is
`recovered-wasi-final.xlsx`. Logged evidence: one real local WASI guest,
227,094,753 fuel, 1,157 stdout bytes and exactly 3,080 recovered XLSX bytes.
Do not use these local measurements as hosting or resource-limit guarantees.
