# Choosing an offline LX optimization profile

Choose by **problem structure**, not variable count or package name.
These are tested fixed cases on pinned offline LX/WASI builds, not
production service guarantees.

| Job | Verified profile | Evidence and limits of the claim |
| --- | --- | --- |
| Convex quadratic objective, affine constraints | CVXPY 1.6.5 with upstream SCIPY canonicalization and native OSQP 1.0.4 | [CVXPY QP](cvxpy-osqp/METERED-CVXPY.md): 2 original decision variables, optimum 5, independently checked error ≤1e−15, 3.82 s local. |
| Already have sparse quadratic matrices | Native OSQP 1.0.4 through its Python API | [Direct Python OSQP](cvxpy-osqp/METERED-OSQP.md): 3 decision variables, optimum 5.2, max checked error 1.12e−12, 2.93 s local. This bypasses CVXPY modeling, not the solver. |
| Continuous convex norm epigraph / SOC | CVXPY + SCS 3.3.2 with direct AMD/QDLDL | [SOC](cvxpy-scs-abi/corrected/README.md): fixed norm/equality model, optimum 5, max error 3.0e−8, 3.41 s local. |
| Continuous convex exponential constraints | Same CVXPY/SCS profile; require explicitly counted exponential cones | [EXP](cvxpy-scs-abi/exponential/README.md): two exponential cones plus one equality, optimum 4, max error 2.14e−9, 2.98 s local. |
| Coupled robust calibration with norm residuals | Same CVXPY/SCS profile; use sparse SOC formulation | [Calibration](cvxpy-scs-abi/calibration/README.md): 64 calibration parameters plus 191 epigraph variables, 191 SOCs and one equality, 574×255 canonical matrix, optimum 1396, max checked error 5.32e−8, 3.33 s local. |

| Real symmetric 2×2 semidefinite cone | **Separate LAPACK/USE_LAPACK-enabled** CVXPY + SCS 3.3.2 direct AMD/QDLDL profile | [PSD](cvxpy-scs-abi/psd/README.md): one PSD cone and equality, optimum 2, max audited error 3.51e−10, 3.58 s local. Earlier non-LAPACK SCS profile cannot project PSD blocks larger than 1. |

[Analytic scalar roots](scipy-scalar-roots/) and [finite QUADPACK integration](scipy-quad-finite/) were also verified separately. These are not evidence that either capability is co-installed with the optimization profiles.

## Reuse safely

1. For a QP, explicitly choose `solver=cp.OSQP` and
   `canon_backend=cp.SCIPY_CANON_BACKEND` on the tested profile.
   For SOC or exponential cones, choose `solver=cp.SCS`,
   the same canonicalizer, and `linear_solver=scs.LinearSolver.QDLDL`.
   The SCIPY canonicalizer translates the model; it is **not** the
   SciPy solver. Do not silently fall back to another solver.
2. Inspect the canonical dimensions, particularly cone types and
   matrix shape. Use a pinned runtime and data ZIP, and a fixed
   one-attempt journal. Require a solver status, actual backend,
   finite outputs and an independent feasibility/objective check.
   For research outputs, check dual feasibility and complementarity
   when available. Retain the original receipt; don't automatically
   rerun an attempt with unknown status.
3. Treat **650 million LX ticks, 96 MiB linear memory and a 20 s
   outer wall timeout** as caps in these local runners. Each
   quoted time includes WASM compilation/setup and one solve; it
   is neither a solver-only measurement nor a prediction.
   LX ticks are not portable instructions or billed usage.

The 64-parameter model validates one coupled sparse structure;
it does **not** establish a maximum size, general scaling, repeated
latency, sparse fill-in tolerance, general PSD scaling, or mixed-integer capability.
Untested cone combinations, other solvers/backends, default CPP
canonicalization and nonconvex problems are outside this evidence.
No hosted chat, Sites, or production MCP support is implied. The
OSQP and SCS WASM builds are distinct profiles, not interchangeable
or proof of co-installation.
