# Sparse integer transport

This fixture asks genuine SciPy 1.18.1 / HiGHS 1.12.0 to solve both the all-continuous LP and the all-integer MILP via `scipy.optimize.milp` (integrality 0 and 1), allocating 76 units across 12 suppliers and 16 destinations. Each case has 57 capacitated decision variables, 28 exact balance constraints, and 114 nonzero matrix entries in a SciPy CSC matrix. The fixture uses the exact compact MILP profile and one solver thread. It tests sparse constraint handling and bounded network allocation; it does not show an integrality gap. The existing two-case MILP test covers that distinction.

The independent verifier requires optimal termination in each case, all lower/upper bounds and integrality (the continuous optimum in this fixture is also integer), exact supply and demand, the recomputed cost and an equal **integer primal/exact LP dual certificate of 860**. The LP lower bound is independently assembled from row potentials and capacity multipliers: six negative reduced-cost lanes must be saturated, 24 positive lanes must be unused, and the other 27 are tight. The verifier has no SciPy or solver dependency.

**Status:** the independent oracle accepted a known mathematically exact feasible reference and rejected a feasible but more expensive cycle move, a fractional flow, wrong cost, and nonoptimal status (10/10 malformed or nonoptimal records refused across both modes). The dual-case launcher passed syntax validation. **No sparse guest has been run.** A host oracle demonstration is not a solver receipt.

Once the pinned compact MILP pair and the public v43 loader and sibling `shim/` tree are recovered by the [ODE recovery helper](../../scipy-ode-bdf/RECOVERY.md), the admission-only step is:

```sh
node --wasm-max-mem-pages=1536 run_once.mjs \
  "$PAIR/highs-metered.wasm" "$PAIR/highs-stdlib.zip" "$RECOVERED/loader.mjs" \
  "$OUT/fresh-sparse-journal" verify
```

Use Node.js 24.24.0. Only when authorized, and with the same nonexistent journal path, replace `verify` by `run`. Use an outer timeout of 20 seconds with a two-second termination grace. The launcher uses the unchanged 650,000,000 tick, 96 MiB and one-thread limits. It creates a durable started record before instantiation and a terminal record after the oracle. If only started is present, leave execution status unknown; do not use a fresh journal to replay it.
