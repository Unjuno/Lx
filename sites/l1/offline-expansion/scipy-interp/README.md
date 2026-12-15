# Legacy SciPy interp1d: exact host result and archived LX blocker

The fixed case uses the same knots and query order as the earlier
[LX boundary fixture](../../examples/wasi_interpolation_boundaries.py),
but calls the public
[SciPy `interp1d` API](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.interp1d.html).
The earlier LX fixture uses `lxscience`; it is not evidence of a
working SciPy interpolation API.

* Knots `[-2,0,1,4]`, values `[6,2,-1,5]`.
* Queries `[4,-2,-0.5,0.25,2.5,0,1]` yielded
  `[5,6,3,1.25,2,2,-1]` on host SciPy 1.17.0 / NumPy 2.3.5.
  Maximum absolute error against the exact rational oracle: **0**.
* Both exact endpoints pass. A point one representable Float64
  outside either endpoint fails with `bounds_error=True`, including
  mixed in-range and out-of-range requests. Explicit asymmetric fill,
  requested in upper/end/low/end order, yielded
  `[59.5,6,-101.25,5]`. The three host regression suites passed.

## Archived LX status: blocked before interpolation

The same **lean archived WASI** used for the genuine SciPy sparse
solver loads SciPy 1.18.1 and NumPy 2.5.4 successfully. Its actual
guest probe reports `ModuleNotFoundError.name == "scipy.interpolate"`
and `analysis_started:false`. Its pinned ZIP has no
`scipy/interpolate/` members, and the companion binary does not
contain the checked static interpolation module names. Recovering
the real API needs the package closure **and** the matching compiled
extensions, not a Python-only imitation.

The distinct archived full reactor carries 29 interpolation members
and the corresponding extension names. Two bounded local Wasmtime
51 attempts stopped in `_initialize` with `wasm trap: interrupt`
and no application output. Increasing the lifecycle timeout from
20 to 90 seconds did not change this; the cause is unresolved.
The full-reactor attempt does not demonstrate interpolation or
availability on the lean archived/runtime Sites target.

## Reproduce the checks

```sh
python3 -B test_scipy_interp1d_legacy.py       # host SciPy
node verify_interp_dependency.mjs "$ARCHIVE" .  # expected missing module, not analysis
```

The full-reactor diagnostic is separate. If reproducing it locally,
copy the verified `$ARCHIVE/host/wasi_python/artifacts/python-stdlib.zip`
to `readonly-lib/python315.zip`, make the file and that dedicated
directory read-only, and run `verify_full_interp_wasi.py` first with
`--verify-only` before running the full diagnostic. No deployment,
library installation, or file access outside the old runtime archive
is part of either check.
