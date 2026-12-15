# LX priority-workflow audit

Source snapshot: Unjuno/Lx `ea29ef3bf670bb490d51a4ac0776ce5eb74a2a79`. This is a read-only
audit, not a re-run or a production inspection. The [114-package
table](LIBRARY-COVERAGE.md) counts a package when there is evidence of
at least one operation; it is not a list of one compatible install.

| Priority area | Verified operations | Not established |
| --- | --- | --- |
| Numerical and symbolic | Hosted v70 NumPy spectrum and SciPy vq; scoped local SymPy factorization/integral/root. In one T guest SciPy LP/FFT/cKDTree; separate I interpolation and Sparse SuperLU. | Arbitrary SciPy/SymPy APIs, original Linux wheels, or all capabilities on one pair. |
| Data and regression | Real pandas nullable ordered join/groupby; Patsy design; fixed OLS substitute; sklearn held-out logistic; real xarray-einstats labeled matmul and fsspec memory ranges. | Native Statsmodels, arbitrary pandas IO, or consolidated end-to-end workflow. |
| ML and explanations | Scoped sklearn held-out tree/KMeans/logistic; XGB/LGB export inference; LightGBM C++ Tree predict and leaf IDs; real C++ TreeSHAP exact case. | Python XGBoost/LightGBM, their training stack, complete sklearn, or Python SHAP TreeExplainer. The C++ evidence does not promote Python package counts. |
| Autodiff and Bayesian | Actual Autograd gradient/Hessian; PyMC proposal/acceptance components and NumPyro diagnostic components. JAX guard extension measured separately from package startup. | Torch/JAX package autodiff, PyMC PyTensor sampling, NumPyro SVI/JAX inference. |
| Optimization | Actual SciPy HiGHS fixed LP; scoped rebuilt CVXPY→OSQP and CVXPY→SCS. Corrected SCS SOC/exp/cal use the same exact metered module in different jobs; PSD uses a distinct LAPACK-enabled module. | General CVXPY, callable arbitrary solvers/cones, standalone Highs package, shared OSQP/SCS module, production use. |
| Exploration | UMAP fuzzy graph with supplied neighbours; bounded HDBSCAN dense fit port and validity arithmetic. | Full UMAP neighbour discovery, layout or JIT; upstream HDBSCAN estimator import/API. |
| Physics and engineering | Genuine scikit-fem Poisson and screened Poisson; genuine ASE Cu EMT; narrow standalone thermal, finite-element and quantum examples. | Full QuTiP/Qobj and PySCF SCF; source components and stand-ins are not equivalent. |
| Scientific I/O | Fixed typed XLSX; local restricted VTU; NetCDF signed int32 files, one writer and one reader under separate pairs. | Full Meshio, OpenPyXL or netCDF4 APIs, binary coverage outside cited cases, or read-after-write within one WASI pair. |

See [exact runtime pairs](EXACT-RUNTIME-MATRIX.md) for archive identity:
the A NetCDF writer is not the V-N reader; V-X XLSX is another pair,
the xarray projection has only an import-compatible mmap shim, and
native modules/archives for different pairs must not be interchanged.
For example T’s LP/FFT/kNN is a proved same-guest combination; the rest
are not merged into that guest by listing them here.

[Owner-only v71 acceptance](../../production-acceptance-v71.md) records
the integer smoke and separate lxscience interpolation-boundary test.
Only NumPy of the 19 priority distributions has a direct v71 test in the
matrix. Five have v70 hosted evidence, and eight have an actual package
operation at some scope. This does not prove all retained jobs, general
agent access, concurrency, stopped-job idempotency, multi-I/O limits,
or equivalent execution on v71. Historical catalog and local receipts
are not fresh production measurements.
