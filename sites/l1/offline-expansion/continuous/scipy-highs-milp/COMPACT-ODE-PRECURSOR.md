# Compact ODE profile as a HiGHS precursor (static audit only)

The [tested compact ODE profile](../scipy-ode-bdf/guest-receipt.json) is a smaller, better-evidenced starting point than trying to recover the older scalar profile. This note does not assert that it can link HiGHS without changes.

- Metered WASM 27,543,386 B, SHA-256 `fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096`; leaves 6,011,046 B under the unchanged 32 MiB cap.
- Raw standard-library ZIP SHA-256 `ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db`, 2,011 entries, all CRCs valid in the audit. Archive includes 69 sparse-related files and six byte-identical dependencies from the [original Python list](PREFLIGHT.md): `_differentiable_functions.py`, `_hessian_update_strategy.py`, `_numdiff.py`, `_optimize.py`, `_linesearch.py`, `_dcsrch.py`.
- Remaining five Python files from that same upstream release: `_milp.py`, `_constraints.py`, `_linprog_highs.py`, `_highspy/__init__.py` and `_highspy/_highs_wrapper.py`. Add exports for `OptimizeWarning` and `OptimizeResult` before importing `Bounds`, `LinearConstraint` and `milp`. Preserve existing ODE/root profile exports.
- The recorded 55-module registry defines `_group_columns`, `_csparsetools` and `_sparsetools`; the exact WASM corroborates their names. No additional sparse or group-column provider was identified as missing by static inspection. This is not a dynamic validation of MILP.
- Still required: reconstruct matching pre-meter native inputs, link the original HiGHS archive and both genuine Python bindings, register qualified names, and recheck imports, size, metering and admission. The measured donor headroom is not a bound on final size.

No link or MILP guest has run for this profile.
