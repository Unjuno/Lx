# Finite-results guard (candidate, not yet retested on L1)

The first [owner-only L1 ZIP run](../../../dispatch/evidence/l1-bootstrap-optional-zip-20261212.json) returned a nonfinite endpoint for finite but extreme input. The wrapper now checks both returned endpoints and raises ValueError. No changes to the upstream SciPy sources or algorithm.

Two local builds matched: 46,343 bytes, SHA-256 `6f0755f9ac0037a64edf547bf34b02e5d1e37d2767928ead8c6e1b2ded25fc1b`. The wrapper-only test used a stub for SciPy's resampling to check preserved finite results, reference arguments/seed, and rejection of NaN, +Inf and -Inf. All three nonfinite subcases failed on the old wrapper and passed on the new wrapper. This does not replace an L1 run of the rebuilt ZIP. The earlier README and live receipts describe the original ZIP.
