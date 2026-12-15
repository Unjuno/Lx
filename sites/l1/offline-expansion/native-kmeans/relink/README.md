# Isolated LX KMeans relink evidence

**Native BLAS compilation and raw relink pass. KMeans fit is unverified.**
There was no production operation or substitution with SciPy kmeans2.

- Compiled the official scikit-learn 1.9.1 Git source
  `sklearn/utils/_cython_blas.pyx` (Git blob
  `04bba80dc561a9b8bd5d6f95b0ac92246245e492`) with the genuine pinned
  SciPy LP64 Cython declaration. The generated C imports
  `scipy.linalg.cython_blas`; the WASI archive exports
  `PyInit__cython_blas`, weighs 197,174 bytes and has SHA-256
  `c350840054ff11de2e53c9dd51bd0b4b858d58a19086126660a2c254ae35032e`.
  This is compiled/linkable evidence, not a guest observation of the capsule.
- Relinked an isolated copy using the original recorded compiler and linker
  argv. All 133 baseline module registrations are preserved in their
  original order, with the BLAS wrapper and the four previously verified
  KMeans kernel archives appended, for 138 registrations. The raw candidate
  is 89,887,072 bytes, SHA-256
  `aa7a51fec6d4e7baf7a9111b0f51809c9ace41f667a6806624d8911c69ab4bf4`.
  No linker stderr. The declared max memory remains 1,536 Wasm pages /
  96 MiB. The raw candidate is **not release-ready and not metered**.
- First production-shaped build gate not reached: baseline-style
  `wasm-opt -Oz` exceeded the 150-second local wall limit. The separate
  unoptimized diagnostic produced 919 MiB raw WAT. The original
  whole-file Python meter was killed (exit 137). The LF streaming
  diagnostic meter matched original output byte-for-byte on a fixture
  with 521 functions and 520 loops (SHA
  `6408f91eac6e5bc361b0d83d4c609c6c2c5d90f735ae01542c1dcfa4c056275e`)
  and transformed the actual large diagnostic WAT successfully
  (53,425 function hooks, 96,360 loop hooks). The next WABT
  `wat2wasm --enable-all` process was killed, exit 137. No metered module
  or guest result from this candidate exists. Exit 137 is the observed
  termination, not a measured peak memory value.
- Exact release-shaped Python assets are independently still needed:
  v59 Python ZIP SHA
  `7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3`.
  The archived boot-only ZIP and old v50 stage cannot substitute for
  that boundary. The inspected 16,777,216-byte v50 prefix hash
  `a88c441f53f1e5fb7e956d7d74365b1d8e9a3813a9f65557187a1568cad73030`
  differs from the required v56 head SHA
  `51a745caef1682c7ee89823011d74068f722387369170a498a6a4d29a8dad68c`.

## Reproduce the compiled result and continue

`build-sklearn-blas-capsule.sh` checks the official Git blob hashes and
uses the archived SciPy Cython declaration staging and WASI toolchain.
`relink-kmeans-static.py` verifies the original inittab and link log,
reuses the compiler arguments, and appends only the five native
registrations. Its result is in `kmeans-raw-link-evidence.json`.

Run the original size optimization with an adequately provisioned
isolated builder, then apply the same meter and inspect the 96 MiB
module ceiling. Do not ship or run the unmetered raw artifact as LX.
Once the exact release-shaped Python archive and scoped package
metadata are available, run the actual legacy KMeans fixture with the
same four points and settings at **96 MiB / 650M L1 fuel**. Until that
terminal receipt shows the expected centers and genuine scikit-learn
identity, estimator acceptance remains blocked. The optional
`replay-kmeans-capsule.mjs` diagnostic is separate from that acceptance
and would use empty Python parent namespaces solely to exercise real
native capsules, not to claim package support.
