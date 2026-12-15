# Two-layer conduction on the archived sparse WASI profile

A new **offline** mixed-boundary problem, separate from the earlier
[scikit-fem 11.0.0 Poisson example](../../../examples/wasi_skfem_11_poisson.py).
The earlier ASE Cu-EMT, H₂ RHF and closed-qubit records are unchanged.

A 2 m × 1 m rectangle of unit depth has conductivities 1 and 4 W/(m·K)
on either side of x = 1 m. Its left and right temperatures are 10 and
30 °C. Both horizontal edges are insulated. There are no internal sources.
The triangular mesh is nonuniform, interface-aligned and exactly represents
the piecewise-affine solution (35 nodes, 48 P1 triangles).

**What runs:** five original modules from the
[scikit-fem 11.0.0 source](https://github.com/kinnala/scikit-fem/tree/f598e787feadcc63f077e41bf95d93a784f6c172)
supply the actual `ElementTriP1.lbasis` at the reference centroid.
`build_slice.py` verifies the six original Git blobs (including the
[BSD license](https://github.com/kinnala/scikit-fem/blob/f598e787feadcc63f077e41bf95d93a784f6c172/LICENSE)),
keeps their bytes intact and adds three empty package markers under an
isolated `lx_tri` namespace. No official wheel or full-package initialization
is claimed. The fixture itself maps the shape gradients, assembles stiffness
using SciPy 1.18.1 COO→CSR, and solves the projected free system by conjugate
gradients using NumPy 2.5.4. This is not the library's mesh, assembly or solver
API, nor a new ASE, PySCF, QuTiP or hosted result.

## Compare the saved result without a guest

Run `python3 -BI verify.py` from this directory. The verifier pins the
terminal, source, oracle and exact output, and checks 43 negative cases.
Use `oracle.py` on plain JSON to recompute the independent reference.
No third-party package or network is needed for readback.

The exact series resistance is 1 + 1/4 = 5/4 K/W. Therefore the
outward heat rates are +16 and −16 W (left, right). Temperatures at
x = [0, 1/8, 1/2, 1, 5/4, 7/4, 2] m are
[10, 12, 18, 26, 27, 29, 30] °C at **all five** y coordinates.
The Dirichlet integral ∫ k|∇T|² dV is 320 W·K, not energy in joules.
Acceptance uses absolute tolerances of 1e−10 K across all nodes, 1e−9 W for
each flux, net imbalance and maximum free residual, and 1e−8 W·K for
the integral. The solver recomputes its residual from the assembled matrix.

**Observed:** one archived WASI CPython 3.15.2 call, exit 0 with no
stderr and a normal observed stop. The guest consumed 303,483,089 fuel
in 2,397 ms (run call only, not compilation). Maximum temperature error
3.59e−13 K, net imbalance 3.48e−13 W, free residual 6.03e−12 W, and
integral error 6.25e−13 W·K. The 708 stdout bytes have SHA-256
`d2154160205ffe1f6745eeb2a014ab9d54afc5f6c9b072d6343c2e24df214fb9`.
Host CPython with NumPy 2.3.5/SciPy 1.17.0 also passed independently
(2.84e−14 K maximum temperature error). Host and guest agree within
tolerance, not byte for byte.

## Reproduce, optionally

Use a clean, LF-preserving checkout of the source commit above, a new
journal directory, Python 3, Node.js 24 and the exact archived runtime and
sparse pair pinned by `run_once.mjs`. The historical runtime, large binaries
and third-party sources are not redistributed here.

```sh
mkdir "$JOURNAL"
python3 -BI build_slice.py "$SK_FEM_CHECKOUT" "$JOURNAL/project.zip"
# Optional host calculation (requires NumPy and SciPy).
python3 -BI layered.py "$JOURNAL/project.zip" | python3 -BI oracle.py
# Explicit new local invocation only, not the readback test.
node run_once.mjs "$ARCHIVED_WASI_RUNTIME" "$ARCHIVED_SPARSE_PROFILE" "$JOURNAL"
```

The read-only ZIP is 20,101 bytes, SHA-256
`432ddf46a60c99fbb6f51a48654a69d90d302f48157b908cad5a0c4572c61d83`.
The runner refuses an existing attempt or terminal. If an attempt has no
terminal, treat it as unresolved: do not automatically replay, change the
journal or delete the start record. Runtime ceilings: 96 MiB linear memory,
500M fuel, 4,000/2,000 bytes stdout/stderr. These are not peak-use
measurements or hosted guarantees.
