# Exact discrete sensitivity analysis (LX offline candidate)

`wasi_sobol_product_table.py` answers a narrow version of “which input
drives the output?” from an integer response table. Rows and columns
represent two independent, uniformly distributed sets of levels. Use
2–32 levels per axis and values between −1,000,000 and 1,000,000.
Fractions are exact. Missing, ragged, constant or noninteger data is
rejected. Multiplying all values by the same nonzero scale does not
change the normalized variance shares.

For `Y=2X+3Z+4XZ` with independent uniform X,Z ∈ {−1,+1}, the three
orthogonal terms contribute 4, 9 and 16 to variance 29. The fixture
returns first-order shares **4/29** and **9/29**, interaction **16/29**,
and total effects **20/29** and **25/29**. It agrees with the analytic
answer, an independent centered-effect/residual oracle and an older
read-only local WASI re-run. This does not estimate indices for
continuous or dependent inputs, do Saltelli sampling, calculate
confidence intervals, or implement the SALib API.

## Official package and readiness

The [SALib 1.5.1 source](https://github.com/SALib/SALib/tree/6fb0a9c144692be5993e50dc99575eab44c192be)
requires `multiprocess` for the package's ProblemSpec path; the
official Sobol modules also import `scipy.stats.qmc` and
`scipy.stats.norm`. These are not in the documented LX SciPy subset.
One older local module lookup saw a SciPy spec but not SciPy stats,
`multiprocess`, `_ctypes` or fork. A module spec does not imply a
working import. The original SALib wheel was not acquired, installed
or loaded. A prior ZIP pack rejected an oversized wheel member.
The finite-table implementation is not used as evidence for SALib.

The [packaging readiness file](dependency-readiness.json) holds
separate official commit and legacy wheel pins for joblib, threadpoolctl
and cachetools. These are unexecuted package candidates, with separate
sequential, native-control and bounded in-memory constraints. Nothing
here authorizes pickle/joblib deserialization of untrusted data.

## Reproduce offline

```sh
python3 -I -S -B wasi_sobol_product_table.py
python3 -B -m unittest discover -s . -p test_wasi_sobol_product_table.py -v
node replay_sobol_readonly_archived.mjs /path/to/pinned/local/archive wasi_sobol_product_table.py
```

The replay pins compressed and decompressed runtime bytes and all eight
transitive shims. It checks package specs without importing their
parent package, then executes this pure-Python calculation. The
[archived result](archived-readonly-evidence.json) is 178 B, SHA-256
`b030ebdeecd0ae2697e8e00f4fbb63a7bcd8790b02e9b8c1b755b58f4166e86f`,
exit 0, empty stderr, **44,050,027** fuel including module lookup.
An earlier 150M diagnostic importing the parent during discovery
stopped at the fuel ceiling; that was not a successful package run.
No current Site was called or modified.

The separate [bulk upstream source check](../../offline-expansion/bulk-intake/source-batch/WASI-EVIDENCE.md) tested a small cachetools operation from an official source snapshot, not from the locked legacy wheel.
