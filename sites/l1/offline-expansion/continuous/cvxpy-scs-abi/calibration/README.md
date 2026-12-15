# Offline LX: CVXPY/SCS graph calibration with 191 cones

**PASS, one local WASI run.** CVXPY 1.6.5 and SCS 3.3.2 solved
a deterministic 64-parameter robust calibration. The actual solver
reported `sparse-direct-amd-qdldl` and optimal status. The canonical
problem had 255 columns and 574 rows: 64 parameters plus 191 epigraph
variables, 191 cones of dimension 3, one affine equality, and no
other cones. This is one medium-size structured case, not a
general benchmark, memory measurement or hosted result.

## Independent optimum

Let each offset be `z_i=x_i−(((7i mod 23)−11)/8)` and let
`w_i=1+(i mod 3)`. The objective sums the weighted norms of
`(z_i+3,4)` and `(z_i−3,4)` and the unweighted norms of
`(z_(i+1)−z_i,2)`. Constraint: `sum(z_i)=0`.
Reflecting the first component of the second data residual gives
two vectors whose sum is (6,8). Their summed norms are therefore
at least 10, with equality only at `z_i=0`. Each graph term is
at least 2. Thus the unique optimal offsets are zero and the
objective is `10×127+2×63=1396`. The equality dual is zero;
each SOC dual has first entry equal to its epigraph weight and
remaining entries equal to the negative weighted unit residual.
Paired derivatives cancel and graph first components vanish,
giving stationarity in the calibration parameters.

Two independent host SciPy SLSQP runs minimized the original
smooth norm sum from distinct displaced starting vectors. Each
returned objective 1396, with max point errors 1.397e−7 and
1.979e−7 in 20 and 22 iterations. Three false primal certificates
were rejected. This host comparison is not a host SCS run.

## Measured

| Quantity | Observation |
| --- | ---: |
| Objective | 1395.999999946788 |
| Objective error against 1396 | 5.3212e−8 (exact emitted decimals) |
| Largest point error (64 parameters) | 5.99054e−12 |
| Max reported cone violation (all 191) | 1.44746e−9 |
| Affine equality residual | 1.21750e−15 |
| Max reported dual error | 7.78755e−12 |
| Iterations | 125 |
| Metered LX ticks | 417,675,237 / 650,000,000 |
| Elapsed | 3.328 s inner, including WASM compile/setup/import and calculation; 3.474 s outer |
| Exit, stdout, stderr | 0, 427 B, 0 B |

The fixture checks all in-guest primal and dual coordinates to
absolute tolerance 1e−4, and emits bounded summaries, not the full
vectors. Independent host readback verified the exact journal
and stdout hash, dimensions, backend and objective/error using
decimal arithmetic. It did not reconstruct non-emitted coordinates.
The measured elapsed time is not solver-only time. The 96 MiB
linear-memory and 20 s outer wall time limits are execution caps,
not measured peak resources. The local runner has no hosted Sites
claim; its `site_worker` label is printed in offline runs.

## Evidence pins

| Item | SHA-256 |
| --- | --- |
| [Fixture](cvxpy_scs_calibration.py) | `7c847ce09af87aca0db0e2c6e6350dbf9f1f2b9207309da63ec1f7ded2089e10` |
| [Runner](run_lx_scs_calibration.mjs) | `ec766655514b058de26aef6aca78adb6c7a96178526f7ed0c32cb447b4c4d38a` |
| [Attempt](lx-attempt.json) | `c7a7264fa7a56b19bfba58961845828f2c0c6e5f89f6b3d94348e1c95290911a` |
| [Terminal](lx-result.json) | `1901835e9362bac84812733bd54b62a699da7b89a57a2490e4c9ecf590228881` |
| Terminal stdout | `2df33d24832def5fb81048ee828fab4d8bdad6bcd02405dbaf36152d2121cb89` |
| Corrected metered WASM | `23547b3420ac41798ddd39fc97fd8d1ee6ce90c907c732f3a82db24bfb15cf6c` |

The pinned runtime and input ZIPs are unchanged from the prior
SOC and EXP passes. No binaries or upstream ZIPs are included.
No repeated run or extrapolation to larger problem classes is
claimed.
