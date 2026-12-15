# Legacy 64×64 Poisson solve, identical right-hand side

This reproduces the [legacy PyAMG numerical workload][fixture]:
4096 unknowns, `A = pyamg.gallery.poisson((64,64), format="csr")`
with the default finite-difference rule, `truth = ones`, and
`b = A @ truth`. This is the unit-scale **finite-difference**
operator, not the 2D finite-element convergence fixture.

The [exact upstream PyAMG 5.3.0 code][stencil] defines the center
as 4, the axis neighbors as −1 and no diagonal coupling. Values
outside the grid are zero. **The outer row and column inside the
64×64 grid are unknowns**, not prescribed zero values. As in the
old `A @ ones`, the integer entries of `b` are 2 in the four
corners, 1 along the other edges and 0 in the interior. The
canonical row-major little-endian binary64 input is **32,768 bytes**,
252 nonzero entries, sum 256, squared norm 264, SHA-256:

```
82fb9f0845c56c938efe3909e4e60096e7f4da21e886b66edce58893d56a657a
```

The RHS is generated exactly, not replaced with a different load.
A separate SciPy sparse Kronecker assembly establishes that every
entry matches the original `A @ ones`. In the guest the numerical
routine accepts the RHS only, with no reference solution supplied.
It applies a discrete sine basis to the separable operator, using
modes `1..64` at angles `πk/65`. The eigenvalue for two modes is
`4 sin²(πk/130)+4 sin²(πl/130)`. The result is independently
checked with a fresh five-point operator application. Host tests
also solve a nonconstant manufactured field and compare the full
fixed-case solution to a direct sparse solve.

## Measured results

| Criterion | Legacy PyAMG result | Archived local LX WASI result | Gate |
| --- | ---: | ---: | ---: |
| Unknowns | 4,096 | 4,096 | Exact shape |
| Relative L² residual | 4.677053207722027e-11 | 9.819593965988606e-15 | < 1e-9 |
| Maximum absolute solution error | 8.981571042454561e-10 | 7.771561172376096e-15 | < 1e-7 |

Legacy results come from the [original record][oldrecord]. The new
result used **one archived local CPython 3.15.2/WASI guest** with
NumPy 2.5.4, no optional dependency bundle, and no external
compute backend. Exit 0, empty stderr, **99,662,424 fuel** under a
450 million replay cap. Complete stdout is 403 B SHA-256
`d5a22ff60b269a0adcd49723b9a56d5b6fbcce7c49ca2edc22f386c68e53cdc1`;
source SHA-256
`8675538411b42130a37fc435f5dc71d66bf299adeb63907800d84283419c7e91`.
It reports an exact SHA of the guest field; this does not imply
that the old or host solver produced identical floating-point bytes.

**Original PyAMG API:** The legacy Linux record did run PyAMG
5.3.0, with its multigrid solver, but **PyAMG did not run in LX**.
The legacy locked wheel is the CPython 3.12 x86-64 manylinux wheel,
SHA-256
`2a69c7974b26b1d5cd5bc0e371c565239199e9032b2ceb97190d492cd6498367`.
The retained WASI stdlib archive has no PyAMG entries. This result
is for the original RHS and operator, not for the original package,
arbitrary sparse systems, or a multigrid port.

## Reproduction

```sh
OPENBLAS_NUM_THREADS=1 python3 -B -m unittest -v test_legacy_poisson64
timeout 24s node verify_poisson64_local.mjs LEGACY_RUNTIME_DIR
```

Host tests: 4/4. The local WASI verifier checks the reviewed loader,
shim, compiled WASM, stdlib archive and source hashes before one
guest starts. Plot placeholders are unused because the fixture
never plots. A timeout, fuel stop or incomplete result is not a
pass. No automatic retry, Sites call, production update, or claim
about current hosted runtime performance was made.

[fixture]: https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L48-L56
[oldrecord]: https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verification-engineering.jsonl#L4
[stencil]: https://github.com/pyamg/pyamg/blob/v5.3.0/pyamg/gallery/laplacian.py#L68-L79
