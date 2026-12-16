# Parameterized LX model integrals and tail sums

This recipe accepts a small UTF-8 JSON file instead of an embedded test fixture. It uses the existing public-v38 WASI core and SciPy 1.18.1 integration overlay without changing the four previously verified cases. There is no Sites update or Linux execution backend.

## Prepare and check

Recover the runtime and `integration.zip` as shown in the [public integration recipe](../scipy-tanhsinh-nsum/README.md). Then, from the checkout root:

```sh
recipe=docs/lx-offline/parameterized-integration
python3 -IB "$recipe/test_workload.py"
node "$recipe/run_workload.mjs" "$work/runtime" "$work/integration.zip" \
  "$recipe/example.json" "$work/new-parameterized-journal" verify
```

Use Node v24.24.0 and Python 3. The preflight pins the runtime and overlay, validates the whole input, and reports `instances:0`. It puts the supplied UTF-8 file in a read-only `/work/workload.json` mount for a future guest. A separately authorized new run uses `run` instead of `verify`, an absent durable journal path, and a **30-second** outer deadline to allow both the bounded guest and independent host oracle. An unresolved start blocks reuse: do not choose another journal to retry. The 650 million fuel, 96 MiB linear-memory maximum and 4,000-byte stdout cap are configuration, not measurements of an arbitrary input.

## JSON input and supported domain

See [example.json](example.json). Use schema version 1, **1–6 cases** with distinct ASCII IDs (1–24 characters), at most **8,192 UTF-8 bytes**, and standard finite JSON numbers. Real fields accept up to 20 significant digits and no more than 20 decimal places.

- **`logistic_gaussian`** returns the log of the mass of `exp(log_weight - ((x-center)/scale)^2/2) × sigmoid(intercept + slope*x)` over the real line. The Gaussian is **unnormalized**. The implementation centers/scales before SciPy's log-domain `tanhsinh`; it does not form values such as `exp(-1100)` directly. Input bounds: `|center| ≤ 1000`, `1e-6 ≤ scale ≤ 1000`, `|intercept| ≤ 1e9`, `|slope| ≤ 1e6`, and `|log_weight| ≤ 1200`. More importantly, both `|intercept+slope*center|` and `|slope*scale|` must be at most 12.
- **`power_sum`** returns the positive infinite sum `Σ weight/(k+shift)^power` starting at integer `start`. Bounds: `1 ≤ start ≤ 64`, `0 ≤ shift ≤ 64`, integer `3 ≤ power ≤ 12`, and `0.001 ≤ weight ≤ 1000`. Direct `nsum` did not converge for the shifted cubic stress case in the host diagnostic. The implementation subtracts each term from its unit-cell integral and uses original SciPy `nsum` for the positive correction, which decays two powers faster. The constant is canceled algebraically before computing the correction. The correction has its own solver tolerance; the separate oracle still certifies the original whole sum. This changes convergence, not the mathematical sum.

## Independent bounds

The [host verifier](verify_workload.py) does not import SciPy. It includes directed Decimal rounding in each enclosure:

- For the Gaussian models it bounds the integral using composite Simpson quadrature on [−10, 10], a global fourth-derivative bound from the Gaussian and logistic factors, and a Gaussian tail bound. Constant logistic factors use an independent closed form. The maximum allowed error bound is **2e−9 absolute** for the standardized kernel mass and **1e−4 absolute** for the returned log mass.
- For the sums it directly adds a finite prefix of the original positive series and encloses the tail with the decreasing-function integral test. It does not share the guest's acceleration formula. The maximum allowed bound is **1e−7 relative**.

A valid input can still fail. The guest reports each failed case by ID with a reason (nonconvergence, evaluation budget, nonfinite result, or solver exception) and returns a nonzero batch exit. It omits a failed estimate rather than presenting it as a value. The independent oracle never certifies an incomplete batch or a result outside its bounds. This bounded workload is not a general arbitrary-function integration API, a proof of performance for every permitted input, or a measurement of production memory/latency.

The six-case example passed the independent oracle in a **host-only** SciPy 1.17.0 diagnostic: worst log-mass error bound 3.44e−10 and worst series relative error bound 4.57e−10. A 291-case host solver-only corner scan also completed, including the slow cubic series at start 64 and shift 64; it was not a 291-case independent certificate. A second [six-case host boundary receipt](host-boundary-receipt.json) certifies scale endpoints `1e-6` and `1000`, center magnitude 1000, log weights ±1200, and series start/shift 64. These cases used at most 4,641 reported evaluations. The worst independent log-mass bound was `3.31e-6` on the tiny-mass corner, and the worst relative series bound was `4.57e-10`. The host certifier took 3.688 seconds, separately from solver time. These are representative boundaries, not a proof for all parameter combinations. ### Observed public-v38 envelope

The [separately journaled offline WASI test](public-v38-validation/terminal.json) passed all six cases in `example.json` with SciPy 1.18.1. The validated examples include width 0.00390625 with standardized slope 12, a log mass of −1110.858, the slow cubic series at start and shift 64, and a positive sum of approximately 5.24e−23.

| Measure | Observed |
| --- | ---: |
| Worst independent log-mass absolute error bound | 3.44e−10 |
| Worst independent series relative error bound | 4.57e−10 |
| Solver evaluations (largest case / total) | 4,641 / 6,892 |
| Fuel used / configured cap | 339,190,682 / 650,000,000 |
| Guest elapsed time, local | 2.812 s |
| Stdout / stderr | 942 bytes / 0 bytes |
| Guests / observed exit | 1 / 0 |

The 96 MiB cap is not a peak measurement. These are six measured offline cases, not general capacity or a Sites acceptance result. The separate host boundary receipt covers additional combinations; only the six cases in this WASI receipt have this measured public runtime evidence.
