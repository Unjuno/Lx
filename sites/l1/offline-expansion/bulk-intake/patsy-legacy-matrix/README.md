# LX archived WASI: Patsy 1.0.2 design matrices

The pinned release uses the actual Patsy API. This reproduces
[LX's saved `1+x` operation](https://github.com/Unjuno/Lx/blob/264763f76943dd7d9b805a05a9b2c4278458a63f/sites/l1/examples/wasi_patsy_fixed.py)
and adds a fixed missing-row regression test. In archived CPython
3.15.2/WASI the guest checked Patsy **1.0.2**, NumPy **2.5.4**, and
Patsy's import origin in the exact read-only dependency ZIP.

## Input and results

The original fixture remains `x = [1,2,3]`, formula `1+x`, columns
`Intercept, x`, exact matrix `[[1,1],[1,2],[1,3]]`.

The regression fixture is `y ~ 1 + x + C(group)`:

| Row | y | x | group |
| ---: | ---: | ---: | --- |
| 0 | 2 | 1 | A |
| 1 | 3 | 2 | B |
| 2 | 4 | NaN | A |
| 3 | NaN | 4 | B |
| 4 | 7 | 5 | A |
| 5 | 9 | 6 | None |

Default handling and explicit `NA_action="drop"` produced the same three
rows, preserving input order: **0, 1, 4**. Exact design columns
`[Intercept, C(group)[T.B], x]`, design **[[1,0,1],[1,1,2],[1,0,5]]**,
response column `y` **[[2],[3],[7]]**. Explicit `NA_action="raise"`
raised `PatsyError` instead of returning a matrix.

## Reproduce

Provide the archived WASI preflight at `$ARCHIVED_PREFLIGHT`, and the
original LX [Patsy dependency ZIP](https://github.com/Unjuno/Lx/blob/264763f76943dd7d9b805a05a9b2c4278458a63f/recovery/research-pack-20261212/patsy-1.0.2.zip)
at `$PINNED_PATSY_ZIP`. Archive size 228,464 B, Git blob
`6cec27cc8bf1c4387b61337c1e4d174a8f2ad82f`, SHA-256
`e924180218c94a5367cef5c29bcd6beef1eacf8e2a759d99e07da04a9115a669`.

```sh
node verify.mjs "$ARCHIVED_PREFLIGHT" "$PINNED_PATSY_ZIP"
```

Measured 318 B stdout, SHA-256
`247c20a96462c4ed3b55c3f8d852763534e36b93d604ff0dad2c093bdf764e0a`,
exit 0, no stderr or trap, 133,727,981 fuel and 3,328 ms on one run.
No dependency blocked these two fixed operations. This is design-matrix
construction with dictionaries/NumPy, not a model fit, pandas-index
behavior, pickling, broader Patsy 1.0.3 compatibility, official wheel
identity, or verification of the current hosted dependency route.
