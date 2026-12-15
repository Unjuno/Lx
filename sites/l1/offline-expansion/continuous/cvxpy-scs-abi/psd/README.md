# Real 2×2 semidefinite optimization on offline LX

**PASS, one fixed CVXPY/SCS run.** This distinct SCS 3.3.2 profile
uses genuine pinned WASI OpenBLAS with `USE_LAPACK=1` and reports
`sparse-direct-amd-qdldl`. The earlier continuous SCS build used
no LAPACK and cannot project genuine PSD blocks larger than one.
Do not substitute these modules or infer co-installation, complex
PSD, larger blocks, general SDP support, or hosted Sites capability.

## Model and oracle

CVXPY 1.6.5 uses its SCIPY canonicalizer and the real SCS backend
to minimize trace(X) under `X >> 0` and `X[0,1]=1` for a real
symmetric 2×2 X. The actual canonical dimensions were one PSD(2)
block and one equality; zero SOC, exponential, nonnegative and
power blocks. Feasible diagonal entries a,b satisfy a,b≥0 and
ab≥1. Therefore a+b≥2, with equality only at a=b=1. The unique
optimum X is the all-ones matrix, objective 2. Equality dual is
−2 and PSD dual is [[1,−1],[−1,1]]; stationary on the symmetric
variable and complementary. The host verified the lower-bound
identity on 201 exact rational boundary points, and the fixture
rejected four malformed certificates. No host SCS solve is claimed.

## Measured once

| Quantity | Result |
| --- | --- |
| Objective | 1.9999999996493503 |
| Primal diagonals | 0.9999999998246751 each |
| Primal off-diagonal | 0.9999999999991509 |
| Equality dual | −1.9999999999176894 |
| PSD dual diagonals / off-diagonal | 0.9999999999794232 / −0.9999999999794233 |
| SCS iterations | 50 |
| LX ticks | 414,450,867 / 650,000,000 |
| Time | 3.577 s including compilation/setup/solve; outer 3.838 s |
| Exit / stdout / stderr | 0 / 467 B / 0 B |

Independent 70-digit Decimal audit on exact emitted decimals:
objective error 3.506497e−10; minimum eigenvalues −1.744758e−10
(primal), −1e−16 (dual); equality residual 8.491e−13; absolute
complementarity 3.489518e−10; stationarity 4.11572e−11. All
passed the declared absolute 1e−6 gate; tiny negative eigenvalues
are reported, not hidden. 96 MiB was a linear-memory cap, not a
peak RSS reading; the outer timeout was 20 s. The shim's
`site_worker` label can occur locally and does not indicate hosting.

## Reproduction identities

| Item | SHA-256 |
| --- | --- |
| [Fixture](cvxpy_scs_psd.py) | `13b0a1bee48f5e8cf567f675dcb4e2c25af7ad3d0a400ab92e095378120b7bea` |
| [Runner](run_lx_scs_psd.mjs) | `df9c4b8869f7f12c11af3ba9d608cf9069ace5b189ab1746ce482669ab9da1de` |
| [Attempt](lx-attempt.json) | `bb2f3c5e22e2b79c668f53efa630119c3dc3e15892b1e445a08f5418e440d45c` |
| [Terminal](lx-result.json) | `41065a548df6b0485ab01bf01898dd118807c05b530a064ebe609b72a24febfb` |
| Terminal stdout | `f84a429be42007927dd5e9696f151feb508022ae5528edc2d7cc2ffe7e455849` |
| [Compact link receipt](scs-link-result.json) | `09b11e3782427f41479a82cee61ea7d548810fbd2b0f2bf0bdacf396225de35f` |
| [Meter receipt](scs-meter-result.json) | `5f284e181dd665e36ae7db76ea1f5e36d24e5178a6ca6dff7ad266f4ed599eb8` |
| Compact WASM (32,025,536 B) | `ebbec2a50c5a5373811717705d57c621d9f6beba5731d381b8205007e7593419` |
| Metered WASM (32,453,156 B) | `4a76f5e9862181693f481de292160c77eb2994512e7f75c970895f854cdd2ff8` |
| CVXPY stdlib ZIP | `3289ffc0378051d94210b8e4cdcc06ab7a3224b13088ac838d9c5fd54b5af29d` |
| SCS Python project ZIP | `ff3a57a55902af92e16b5a746c502f34812b79569f98f3b06facddc509807764` |
| LX shim | `4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5` |
| 64-blob source lock | `b64c9b271a24be57209ce8a66545d4f9a0d3ed961ae1d7556139048e7d9dca7b` |
| WASI OpenBLAS archive | `81d7c1f41050e67a6751631d4052991e82eea64bd6771d0288a4edb5165bc234` |
| Compile/link driver | `d1a460a3952f6ee11b5aaf161d2e26575054faf0e6d632487cf1021e506a767a` |
| Meter driver | `0066988abf97f78cb4ddcd937e7894c8365c43bd90ec65284428882f783b5ac4` |

SCS Python wrapper `23dc1c94606aa2a3367830f7e69d228f9bcca144`,
SCS core `f0036c3aea2b8e3d371f3c5e2ea23a1639ee8354`;
the previous signal and callback ABI corrections are unchanged.
The compile/link driver adds only `USE_LAPACK=1` to that already
verified source profile. The meter proof restores all 33,858 function
bodies and counts 72,993 loop debits, with identical 42 imports
and 40–96 MiB linear-memory declaration. The original solver
profile is still pinned by metered SHA `23547b34…`, separate from
this test. No binaries or upstream ZIPs are included. Use the
runner's dry checks and a fresh journal only for a separately
approved new attempt; the recorded trial was not rerun.
