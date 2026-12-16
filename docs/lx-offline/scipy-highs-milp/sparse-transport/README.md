# Sparse fixed-charge freight allocation

Genuine SciPy HiGHS chooses how to move 76 integral units from 12 suppliers to 16 destinations across 57 capacitated lanes. Three premium lanes charge a fixed activation fee; opening a lane allows flow up to its capacity. There are 60 variables, 31 constraints, and 120 nonzeros in the CSC matrix. The continuous LP relaxes all the integrality conditions, using partial activation to buy partial capacity.

| Case | Activation decisions | Exact objective |
| --- | --- | ---: |
| Continuous LP | `(3/7, 3/7, 1/3)` | `18457/21 ≈ 878.9048` |
| Integer MILP | `(1, 0, 1)` | `898` |

The integrality gap is `401/21 ≈ 19.0952`, 2.17% of the continuous lower bound. In contrast to an independent toy example, the activation variables gate links in the actual transportation network.

## Independent optimality proof

For node potentials `p`, a flow with demand/supply vector `b` and residual costs `r = c − Aᵀp` has objective `p·b + Σ rᵢxᵢ`. As `0 ≤ xᵢ ≤ capᵢ`, a lower bound is `p·b + Σ min(0,rᵢ)capᵢ`. The [oracle](oracle.py) evaluates that bound with standard-library exact rational arithmetic. It verifies both primal solutions against the model and their recomputed costs.

- For the continuous solution, the best activation at any fixed flow is `y=x/cap` on each fee lane; substitute that into cost and verify a global bound of `18457/21`.
- For the integer solution, reason over all eight binary masks. Close unactivated lanes, add the purchased fees and apply a separately supplied potential to each capacity set. The smallest bound is 898 at mask `101` and the solution attains it. The oracle does not enumerate freight vectors or trust the solver's reported gap.

**Evidence:** the unchanged fixture solved both cases with native host SciPy 1.17.0; the independent oracle rejected 14 adversarial records, including a feasible but nonoptimal cost-920 allocation. See [host diagnostic receipt](host-receipt.json). This host run is not accepted by the target gate. **Both cases also passed in one actual SciPy 1.18.1 / Python 3.15.2 WASI guest.** Its [start record](guest-started.json) and [exact terminal receipt](guest-receipt.json) show 381,833,073/650,000,000 fuel, 3.828 s, exit 0, empty stderr, no trap, and the expected rational gap. The [separate historical MILP receipt](../guest-receipt.json) does not cover this model and was not replayed.

## Target admission and deliberate one-run test

Recover the exact HiGHS runtime pair and the [public v43 loader and shim](../../scipy-ode-bdf/RECOVERY.md). Use Node 24.24.0 and an absent journal path:

```sh
node --wasm-max-mem-pages=1536 run_once.mjs \
  "$PAIR/highs-metered.wasm" "$PAIR/highs-stdlib.zip" "$RECOVERED/loader.mjs" \
  "$OUT/fresh-gap-journal" verify
```

`verify` runs admission only and creates no journal. Only for a deliberately authorized fresh local test, replace `verify` by `run`, use Python 3 and an outer timeout of 20 seconds with a two-second termination grace. Limits remain 650,000,000 fuel, 96 MiB memory and one HiGHS thread. A started journal without a terminal record is unknown; do not replay it.
