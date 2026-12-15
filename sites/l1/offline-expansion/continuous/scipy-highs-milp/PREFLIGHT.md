# SciPy HiGHS MILP preflight (not executed)

Target: the unchanged SciPy 1.18.1 `scipy.optimize.milp` implementation and its vendored HiGHS 1.12.0. This is not the historical standalone highspy wheel. The SciPy source archive SHA-256 is `52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307`.

From the original `scipy/optimize` tree take these 11 unchanged Python files: `_milp.py`, `_constraints.py`, `_linprog_highs.py`, `_differentiable_functions.py`, `_hessian_update_strategy.py`, `_numdiff.py`, `_optimize.py`, `_linesearch.py`, `_dcsrch.py`, `_highspy/__init__.py`, and `_highspy/_highs_wrapper.py`. Export `_optimize.OptimizeWarning` and `OptimizeResult` before `_constraints.Bounds` and `LinearConstraint`, then export `_milp.milp`. The native wrapper imports `OptimizeWarning` from the package; the full upstream package initializer also loads unrelated solvers and is not part of this slice.

| Retained input | SHA-256 |
| --- | --- |
| Thin `libhighs.a` archive | `60514d2b58c512c4695635df7c4711fd2de5d6041c7dda1f0e430bef9d109a9a` |
| Ordered member digest (176 original members, 8,249,402 B) | `bc4e4de1c1c0c1ab420a4a38b0e7c2c1a80c22cffbd531c46d817c20116857cd` |
| Inner WASM object for `_core` | `2afaced258b5387f9cd6796854850b66ca228361806fe9c99573b427ef902721` |
| Inner WASM object for `_highs_options` | `456b3a5fdfbd6615514e3575a8f1e6f2dbb684990a3399e307dad5f88784123d` |
| Prior generated audit manifest | `20c1486b2b1c94db9321be81b9656ff41ef5297b07c5a7072386519878fd6232` |

The retained v32 sparse archive's standard-library ZIP (SHA-256 `7f373d5df6ea7546b975a88af6589928806b7c12a6bcaa021981e5a56e440415`) contains nine direct outer Python dependencies but no optimize files. The previous scalar ZIP `12bf2dab4619d06d2816a821e764103a626a07b3c0ccedba66c9709c19e5efc0` was not found. A ZIP member inventory does not prove that the native registrations are present in the corresponding WASM.

Before considering a run: verify matching Python/native inputs; register both HiGHS bindings in their qualified package context; verify genuine sparse and `_group_columns` providers; then check link imports and existing admission limits. No specific linker failure has been observed because no link ran. No import, MILP solve, or WASI guest ran. The [separate acceptance case](../NEXT-WASI-SOLVER-AND-TRAINING-CASES.md) has an independent analytic integer optimum of -6 and relaxation optimum of -20/3.
