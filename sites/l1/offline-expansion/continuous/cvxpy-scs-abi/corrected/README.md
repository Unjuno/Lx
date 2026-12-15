# CVXPY → SCS on offline LX: corrected ABI and conic result

**PASS for one fixed second-order-cone problem.** In the corrected,
metered LX WASI guest, CVXPY 1.6.5 used its SCIPY canonicalizer and
SCS 3.3.2's native `sparse-direct-amd-qdldl` backend. The program
solves `min t: norm((x,y),2) ≤ t, 3x+4y=25` using the public CVXPY API;
it does not substitute another solver. This is not a hosted Site result
or a claim of support for all cones, backends or CVXPY programs.

## Artifacts and exact identities

| Item | SHA-256 |
| --- | --- |
| [Corrected runner](run_lx_scs_noargs.mjs) | `60872596acd46b1cf7fd175619ec1aec6bf705aae4a277b22f67705e7f85ed2d` |
| [Fixture](cvxpy_scs_soc.py), identical in both runs | `d0cbf41851b9eecc986570fbee6df2d94aaff62d5029324de0bbeec2093cbfb8` |
| [Corrected attempt](lx-attempt.json) | `3ea4d50d64c7f0c1d77d25600c8c99a9d37c1ec2dc4c0f50489113a32fa5b8b6` |
| [Corrected terminal](lx-result.json) | `d8e2fe3cc2b843f725902690a536a5dd09656e1a83071eaeb78490c1da3d1001` |
| Corrected compact SCS module, 32,014,421 B | `63276526bf0661bca86fef505b6c411905e5fb62a30f662abfa5a9527dd041a6` |
| Corrected metered SCS module, 32,441,945 B | `23547b3420ac41798ddd39fc97fd8d1ee6ce90c907c732f3a82db24bfb15cf6c` |
| [Corrected link receipt](scs-link-result.json) | `74e031678d4b4b5dfbabd9059c2891d8f57209033904d80e9a09fa15a73914d1` |
| [Corrected meter receipt](scs-meter-result.json) | `62e78cc596fc81422d96dd091a7facd2bb08f7fb79bd5f448c687259db0c6387` |
| Meter driver, tmpfs-only location change | `eda1621df0a3583fdf4dd6dae264a09725d225b7960f0196447b2e99d7e5810e` |
| Reused streaming meter, unchanged | `9adb08a6f7ae981b5aaa57485e7b11148f1dd3941ac217614a33676cd2f30d2e` |
| Upstream 64-blob source lock | `b64c9b271a24be57209ce8a66545d4f9a0d3ed961ae1d7556139048e7d9dca7b` |
| SCS Python project ZIP, unchanged | `ff3a57a55902af92e16b5a746c502f34812b79569f98f3b06facddc509807764` |
| LX loader, unchanged | `4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5` |
| CVXPY stdlib ZIP, unchanged | `3289ffc0378051d94210b8e4cdcc06ab7a3224b13088ac838d9c5fd54b5af29d` |

SCS Python wrapper pin `23dc1c94606aa2a3367830f7e69d228f9bcca144`,
core `f0036c3aea2b8e3d371f3c5e2ea23a1639ee8354`. The packet contains
neither source ZIPs nor binaries. Input ZIPs were read-only in memory.
The local loader's `runtime: site_worker` label is not evidence of a
hosted run.

## Controlled ABI comparison

The first metered trial ended with `runtime_trap`, no stdout/stderr,
401,949,970 ticks. It did not time out or exhaust fuel. CPython defines
the `METH_NOARGS` dispatcher as a two-argument function-pointer call;
the three original registered functions accepted one argument.
Compiler type controls rejected the three original signatures and
accepted the three corrected signatures. Two tampered-source inputs
were rejected.

The compact modules before (`5deb8058…`) and after (`63276526…`) have
equal size and the same section set. Only sections 3 (function) and
10 (code) differ. Only defined-function offsets zero-based **5319,
5320 and 5321** differ in both sections. Each type changes from index
0, `(i32) → i32`, to index 1, `(i32,i32) → i32`. The other 33,852
function bodies and all other sections are byte-identical. The
separate metering verification recovers all 33,855 corrected bodies
by removing 33,855 entry and 72,972 loop debits. The uncorrected trial
and the later storage failure before tmpfs metering remain separate;
the storage failure was not a guest run. The one-variable controlled
change strongly supports the ABI explanation, but no original trap
frame was recorded.

## Independent numerical audit

The equality yields `x=3+4s, y=4−3s`. Thus
`x²+y²=25+25s²` and the unique optimum is (3,4,5), with equality and
cone multipliers (−1/5,1). Exact rational host controls checked the
identity at 201 points and rejected five bad certificates.

| Quantity | Measured |
| --- | ---: |
| x, y | 2.9999999999779168, 3.999999999970558 |
| t | 4.999999970007867 |
| Equality / cone duals | −0.19999999937533555 / 0.9999999999999863 |
| Iterations | 75 |
| Max checked absolute error | 2.9992133e−8 (threshold 1e−5) |
| Cone feasibility violation | 2.995532948e−8 |
| Equality residual | 1.840176e−10 |
| Max stationarity residual | 2.4986470032e−9 |
| LX ticks | 412,833,930 / 650,000,000 |
| Elapsed | 3.408 s incl. setup; outer process 3.694 s |
| Exit / stdout / stderr | 0 / 260 B / 0 B |

The audit recomputed the residuals at 60-digit decimal precision from
the exact emitted decimal values and verified stdout SHA-256
`a510329e7187e7aecc67cdb6564b962bac531ca6983af0ddef9b8b2ff2ed083c`.
Memory cap was 96 MiB linear memory, not a peak host memory reading.
The timing is one local observation, not a benchmark.

## Next distinct capability: exponential cone

Test geometric convex optimization using the same exact SCS backend,
but require at least two exponential cones and zero SOC or PSD cones.
Minimize `exp(x)+exp(y)` subject to `x+y=2 log(2)`. For
`a=exp(x)>0`, feasibility gives `exp(y)=4/a`, and objective minus 4
is `(a−2)²/a`. The unique optimum is `x=y=log(2)`, objective 4, and
the equality multiplier is −2. A test should record and independently
check canonical cone dimensions, the objective, equality feasibility,
duality, and actual QDLDL backend. This would exercise exponential-cone
projection absent from the successful SOC test. It has not been run.
