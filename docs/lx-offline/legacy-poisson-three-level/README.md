# Original three-level Poisson convergence case

The [original Linux Poisson calculation](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L15-L34)
uses a unit square, load `2*pi**2 sin(pi*x) sin(pi*y)`, P1 triangles,
degree-five quadrature, and refinements 3, 4 and 5. This is not the separate
single-level [VTU example](../skfem-poisson-vtu/), which uses a doubled load.
The scientific operations of the original are unchanged; nine fixed nodal
probes are included here to support an independent check.

| Refinement | DOFs | L2 error |
| --- | ---: | ---: |
| 3 | 81 | 0.02113367133 |
| 4 | 289 | 0.00537749007 |
| 5 | 1089 | 0.00135043967 |

The reductions are 3.930 and 3.982, and the largest relative residual is
`3.293e-14`. The independent checker assembles exact loads for the five-point
stiffness operator, solves by a tensor sine basis, and uses the P1 mass
matrix for the exact integrated square error. Relative to that distinct
method (not the guest's finite quadrature), the largest L2 difference is
`8.98e-7`, and the largest of nine node differences is `7.51e-8`.

## Evidence and limits

The exact scikit-fem 11.0.0 wheel supplies verified original Python files and
metadata with no source edits. Its license is preserved under an allowed
filename. [The native record](host-evidence.json) is separate from the
[actual local WASI terminal](wasi-terminal.json): one guest stopped successfully
after 2.999 s, using 456,594,009 of 650 million fuel. NumPy 2.5.4 and SciPy
1.18.1 are newer than the legacy Linux dependencies.

The local run used the v71 source handler, its identified metered WASM, and
the public compact stdlib donor, not the active serving artifact or real R2.
It seeded the already verified 622,740-byte read-only directory into mock
storage. The output and receipt matched on a separate read after a +24-hour
**simulated** clock change. This does not prove hosted transfer, current
deployment support, real retention, or general scikit-fem compatibility.

## Saved-result and local preparation

`python3 -IB verify_saved.py` checks the two recorded receipts and the
independent scientific reference without starting a guest.

`python3 -IB prepare.py /path/to/scikit_fem-11.0.0-py3-none-any.whl`
reports both fixed artifact IDs without network or uploads. The original
wheel hash is pinned in the script. Add `--write ABSENT_LOCAL_DIRECTORY`
only for local preparation. A separately authorized isolated run uses
`node run_once.mjs VERIFIED_SITE_SOURCE VERIFIED_DIST_SERVER_WASI PREPARED FRESH_JOURNAL_PREFIX`.
An existing start or terminal blocks replay.
