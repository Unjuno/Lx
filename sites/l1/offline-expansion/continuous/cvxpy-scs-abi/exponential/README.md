# Offline LX: two exponential cones with CVXPY and SCS

**PASS for a fixed exponential-cone optimization.** CVXPY 1.6.5,
using its SCIPY canonicalizer, passed this model to the genuine
SCS 3.3.2 `sparse-direct-amd-qdldl` backend. The runner checked
the conic dimensions: **two exponential cones and one equality
(zero-cone block)**, no SOC, PSD, nonnegative or power blocks.
The earlier [SOC trial](../corrected/README.md) is a separate
model and a separate launch, on the same metered solver.

## One measured launch

| Quantity | Result |
| --- | ---: |
| x, y | 0.693147180563853, 0.6931471805638534 |
| u, v | 2.000000001031713, 2.0000000011046306 |
| Objective | 4.0000000021363435 |
| Equality dual | −1.9999999988625485 |
| Cone dual 1 | (−1.999999999246449, −0.6137056375660869, 0.999999999081828) |
| Cone dual 2 | (−1.9999999992464499, −0.6137056375660869, 0.9999999990818285) |
| SCS iterations | 125 |
| LX ticks | 413,226,410 / 650,000,000 |
| Elapsed | 2.977 s including setup; outer 3.221 s |
| Exit / stdout / stderr | 0 / 518 B / 0 B |

Node 24.24.0 ran the local LX WASI shim with 96 MiB **linear
memory cap**, not a measured RSS, and a 20 s outer timeout. Input
buffers were read-only. The loader reports `site_worker` for
local runs too; this result is not from a hosted Site.

## Independent certificate

The actual model is `min u+v`, with two constraints
`exp(x)≤u, exp(y)≤v` explicitly written as exponential cones,
and `x+y=2 log 2`. Let `a=exp(x)>0`. Then `exp(y)=4/a`;
at the tight epigraph the gap to 4 is `(a−2)²/a`. This is zero
only at `x=y=log 2, u=v=2`. The equality multiplier is −2 and
each cone dual is `(−2, 2(log 2−1), 1)`. For a dual vector
`(r,s,w)` here, `r<0` and `−r exp(s/r)≤e w`; optimum
complementarity holds. The host checked the objective identity
at 121 exact rational transformed points and rejected six bad
certificates. No host CVXPY or SCS solve is claimed.

Using 70-digit Decimal arithmetic on the exact emitted decimals,
an independent audit found primal and dual cone violations zero
at displayed precision, equality residual 7.816e−12,
stationarity residual 9.182e−10, complementarity residual
1.097e−9, and objective error 2.1363435e−9. All passed the
predeclared tolerance of 1e−5. The unchanged stored stdout
SHA-256 links the audit to the terminal.

## Exact evidence

| Item | SHA-256 |
| --- | --- |
| [Fixture](cvxpy_scs_exp.py) | `bfcaa189a36b62957e36539b1a38d94aba68bc4c4e1b259034feb2007e24ce6e` |
| [Runner](run_lx_scs_exp.mjs) | `ecdd651314039ac6b7fd4f2ec5e30de70470a4217599ee384661bbd34e98ef18` |
| [Attempt](lx-attempt.json) | `9ec0fbea110c7f1e858bd1b8a18f3fc1e3a27d08eb30241c419d293ed282ab7f` |
| [Terminal](lx-result.json) | `c6075bdc709bd2cc3427e67c3a365d20597b59805af541e3c20509cb149db34f` |
| Terminal stdout | `c5a1c29b0e726eeb9e02d1b8ad34f5cbc493a830a6b43c9cd3ad189fca6acf7d` |
| Metered solver, 32,441,945 B | `23547b3420ac41798ddd39fc97fd8d1ee6ce90c907c732f3a82db24bfb15cf6c` |
| CVXPY stdlib ZIP | `3289ffc0378051d94210b8e4cdcc06ab7a3224b13088ac838d9c5fd54b5af29d` |
| SCS project ZIP | `ff3a57a55902af92e16b5a746c502f34812b79569f98f3b06facddc509807764` |

The metered solver and two ZIPs are unchanged from the SOC pass.
The packet contains no binaries or upstream source ZIPs.

## Confirmed optimization scope

Two distinct fixed convex **continuous conic programs** pass via
the public CVXPY API: a Euclidean-norm epigraph with an affine
equality (SOC), and a sum of two exponentials under an affine
equality (exponential cones). Each independently certifies
primal feasibility, objective, dual values and genuine native
backend under unchanged caps. Separately, the earlier
[OSQP QP](../../cvxpy-osqp/METERED-CVXPY.md) covers a fixed
linearly constrained quadratic objective. None establish full
cone-library or solver-API parity, semidefinite or mixed-integer
support, other backends, large-problem performance, or deployed
Site availability.
