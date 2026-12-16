# Offline SciPy HiGHS MILP

The original SciPy 1.18.1 `scipy.optimize.milp` (vendored HiGHS 1.12.0) passed two cases in **one offline WASI instance**. This is not the Linux `highspy` package, general SciPy compatibility, or a Sites deployment.

Minimize `−3x−2y` subject to `2x+y≤4`, `x+2y≤4`, and nonnegative variables. The integer optimum is **−6 at (2, 0)**; the continuous relaxation is **−20/3 at (4/3, 4/3)**. [The independent oracle](oracle.py) enumerates the six feasible integer points and checks the relaxation against an exact rational bound, including feasibility and objective consistency at `1e-7`.

[The captured receipt](guest-receipt.json) records exit 0, empty stderr, 3.681 s elapsed in the local runner, and 381,043,239/650,000,000 fuel. Both native provider names were verified. The fixture requests `threads=1`; SciPy's expected notice says that the option is forwarded to HiGHS. Guest memory was capped at 96 MiB, not measured at 96 MiB.

## Verify the exact runtime without running a guest

This directory distributes text only. Obtain the already-built **31,880,986-byte metered WASM**, the **15,134,095-byte raw standard-library ZIP**, and the exact archived `site-wasi-runtime.mjs` with its sibling `shim/`. The receipt and launcher pin them; the public checkout does not fetch these files. Start with the [public-source recovery guide](COLD-PUBLIC.md) for the Python ZIP and the planned cold native reconstruction. The clean native rebuild is still unverified. The separate [offline build inputs](https://github.com/Unjuno/Lx/tree/0a5aaee68aee41b08e1cbaab6f671cb599c01f8a/sites/l1/offline-expansion/continuous/scipy-highs-milp) include the ZIP overlay builder and native registration patch, not a self-contained binary release.

```sh
node --wasm-max-mem-pages=1536 run_once.mjs \
  CANDIDATE.wasm STDLIB.zip ARCHIVED_LOADER.mjs FRESH_JOURNAL verify
```

Use Node 24.24.0. The final argument `verify` checks the pins, imports, and memory without instantiating the guest or creating a journal. Only for a separately authorized new local test, use `run` in place of `verify` with Python 3 and an outer timeout (20 seconds, with a 2-second termination grace). The launcher journals before one instantiation and then runs the host oracle against captured stdout. Never retry a journal that already exists, including one with no terminal result. The launcher here is a reusable verifier, not the historical wrapper identified in the receipt.

## Sparse fixed-charge allocation

The [sparse freight fixture](sparse-transport/README.md) has 60 variables and 120 nonzeros. The same model's verified native-host LP and MILP costs are `18457/21` and `898`, with an exact `401/21` integrality gap. [Both cases passed](sparse-transport/guest-receipt.json) in one actual offline SciPy 1.18.1 WASI guest, with the rebuilt exact runtime pair, at 381,833,073/650,000,000 fuel in 3.828 s.

## Data-only LX jobs

The [normal LX job adapter](lx-job/README.md) accepts bounded sparse JSON data without generating source per problem. Its read-only dataset mount and independent recovery check passed an actual offline 60-variable WASI MILP run. No hosted version or new cold rebuild is implied.
