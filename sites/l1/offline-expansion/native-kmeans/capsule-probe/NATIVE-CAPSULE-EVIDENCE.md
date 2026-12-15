# KMeans candidate: actual native registry and BLAS evidence

**Native-module diagnostic PASS; KMeans fit not part of this test.**

- Metered candidate: 57,189,096 bytes, SHA-256
  `0dbcff23143643751e658dc87a10aa9f998667e7c7644a226de20903072a0819`.
  It has the retained 96 MiB max and was run with the ordinary 650M fuel
  ceiling, not a larger local budget.
- The real WASI runtime registered 138 compiled names: all 133 baseline
  names plus the four KMeans native kernels and
  `sklearn.utils._cython_blas`. Both the SciPy BLAS module and sklearn
  wrapper were observed as CPython built-ins with actual Cython capsules.
- The real linked BLAS wrapper multiplied `[[1,2],[3,4]]` by
  `[[5,6],[7,8]]` and returned exactly `[[19,22],[43,50]]` for both
  float32 and float64, using the two explicit Cython fused overloads.
  This run spent 101,987,688 / 650,000,000 fuel, exited 0 and had no stderr.
  The exact 551 output bytes have SHA-256
  `c9824d09c1c0fe681f87e5454a7de432707d20532dcf5e4ee9b7028d039171eb`.
- The first probe reached the genuine wrapper but failed before performing
  multiplication: its Python float scalar selected the double overload
  while the supplied buffer was float32. The one correction selected the
  matching fused overload, without changing Wasm, operands, or limits.
  The first terminal receipt remains separate.
- This diagnostic verified the boot-only Python ZIP
  `b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1`,
  which lacks the sklearn Python package. Empty parent package namespaces
  were used solely to load the real compiled modules. They do not provide
  an estimator, any scikit-learn package metadata, or a substitute BLAS
  implementation. No hosted service was contacted.

Estimation is a separate test. The guarded replay verifies the exact
33,388,683-byte v59 Python ZIP at SHA-256
`7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3`
before it compiles or runs any guest. The wrong/boot-only ZIP was actually
rejected before compilation. It also requires the immutable original
legacy fixture and exact metered candidate. Do not count this native
diagnostic as an estimator result.
