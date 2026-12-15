# Legacy square Poisson P1 convergence: fill only the two missing sizes

The [legacy engineering case][legacy] solves
`−Δu = 2π² sin(πx)sin(πy)` on the unit square, with a zero
Dirichlet boundary, via P1 triangles and order-5 quadrature. The
exact field is `sin(πx)sin(πy)`. Refinements 3, 4, 5 give
8, 16, and 32 intervals per axis. The original pass requires
finest error < 0.002, successive refinement ratios > 3.3, and all
interior relative L² residuals < 1e-9. Its [recorded reference][oldmetrics]
has all three errors and residuals.

The new guest **solves 8 and 32 only**. It assembles the same
quadrature load on congruent right triangles, uses the zero
Dirichlet degrees of freedom, and integrates L² error against
the same analytic field. For this one uniform triangulation, the
assembled P1 stiffness is exactly the five-point stencil:
diagonal 4, axis neighbors −1, diagonal-edge coupling zero.
The last fact follows because the two opposing angles are right
angles. The orthogonal sine basis diagonalizes this operator;
eigenvalues are
`4 sin²(πk/(2n)) + 4 sin²(πl/(2n))` for interior modes
`1 ≤ k,l < n`. This solve does not require dense full-mesh
stiffness storage, SciPy sparse or scikit-fem. It is **not**
an arbitrary-domain mesher or a scikit-fem API implementation.

## Evidence by size

| Intervals/axis | DOFs | Legacy L² error | LX L² error | LX relative L² residual | Evidence |
| ---: | ---: | ---: | ---: | ---: | --- |
| 8 | 81 | 0.02113367133382839 | 0.021133671333829023 | 1.29055592246e-15 | New archived local WASI |
| 16 | 289 | 0.005377490066390039 | 0.00537749 (published rounded) | < 5.86e-10 (derived bound) | Prior hosted v70; not rerun |
| 32 | 1,089 | 0.0013504396716634975 | 0.001350439671663084 | 2.32666323825e-14 | New archived local WASI |

Both measured missing-size errors match their legacy reference to
absolute tolerance 5e-13, with exact zero boundary values. The 16
case reuses the [published 289-DOF result][retained] and the
[issuing program's pre-rounding guard][guard]:
`|E₁₆ − 0.005377490066390415| ≤ 5e-13`. From the conservative
endpoints of that interval, the refinement ratios have lower
bounds **3.93002517363** and **3.98202909669**. The fine result
is below 0.002.

The prior middle solve measured an L∞ relative residual internally
and checked `||r||∞/||f||∞ ≤ 1e-10`; its measured L² residual was
not published. To bound it without replay: the 225 interior
unknowns give `||r||₂ ≤ 15 ||r||∞`. For the nine central
interior nodes with i,j in 7–9, every incident quadrature point
is in `[3/8,5/8]²`. The manufactured load there is at least
`sin²(3π/8)` times its global upper bound, and all interior
nodal basis functions have the same positive, congruent
quadrature-weighted support integral. Therefore
`||f||₂ ≥ 3 sin²(3π/8) ||f||∞` and
`||r||₂/||f||₂ ≤ 15e-10/(3 sin²(3π/8)) < 5.86e-10`.
This is an inference from the prior observed-success source guard,
not a new middle-grid measurement. The host test builds the
middle load only; it does not solve it.

## Reproduction and resource limits

```sh
OPENBLAS_NUM_THREADS=1 python3 -B -m unittest -v test_poisson_convergence
timeout 24s node verify_missing_fem_local.mjs LEGACY_RUNTIME_DIR
```

Host: **4/4** tests; independent old CSR assembly/solve on the two
missing sizes only, a distinct exact sine mode, load-only bridge,
and complete-output check. The optional local runner verifies
the source and full archived runtime/shim hashes before executing
one guest. It supplies only unused placeholder plot assets, and
the guest never plots. It needs the archived, previously reviewed
CPython 3.15.2/WASI NumPy bundle.

One actual archived local job completed both missing sizes with
**99,376,188 fuel** under a 450 million cap, exit 0 and empty stderr.
Complete stdout is 311 bytes SHA-256
`ab3117c40a4c4fdf055cfac5599d81267cf1336547af1f47fe89d9af8dd1366e`;
source SHA-256
`883da60415510bf8f235f936a934093c7a9cc3f266c12a673c6f649c120631e9`.
A fuel stop, memory stop or missing output is a failed measurement,
not a convergence pass. No automatic retry or Sites call is involved.

This closes the fixed legacy numerical gates using **mixed
evidence** (new archived WASI plus a prior v70 production fixture).
It does not establish all three on the same current hosted build
or certify higher resolutions or general FEM performance.

[legacy]: https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L15-L34
[oldmetrics]: https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verification-engineering.jsonl#L2
[retained]: https://github.com/Unjuno/Lx/blob/264763f/sites/l1/examples/README.md#L14
[guard]: https://github.com/Unjuno/Lx/blob/264763f/sites/l1/examples/wasi_fem_2d.py
