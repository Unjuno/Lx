# LX development handoff

Updated 2026-12-16 JST. Scope: offline development; no Sites deployment. Keep this document on main so another maintainer can continue without the originating chat or cloud workspace.

## Start here

- **Owner:** Unjuno. **Implementation responsibility:** the current LX maintainer. Keep one writer for each change and a separate reviewer for native-link and numerical acceptance evidence.
- **Purpose:** recover legacy scientific workloads in LX without a separate Linux execution backend. Track usable API workflows, not only import counts. Validate on an identified WASM/stdlib pair and distinguish offline tests from hosted deployment.
- [Verified work and coverage snapshot](https://github.com/Unjuno/Lx/tree/4dc75da89dade6f1db636a8d52b55b6fcc14a08a/sites/l1/offline-expansion/continuous) is the immutable starting point for staged integration. It is not a dependency on a moving development branch.
- Merge small reviewed changes into main, starting with documentation, usable offline workflows and their evidence. Do not merge the whole divergence or change deployment/configuration as a side effect. Update this page in every batch that changes what the next maintainer should do.

## What works and what does not

| Area | Verified | Next maintainer action |
| --- | --- | --- |
| SciPy integration and sums | `tanhsinh` / `nsum`: four analytic cases passed on both archived v33 and publicly recovered v38; output is byte-identical. | [Public rebuild, independent verifier and receipts](lx-offline/scipy-tanhsinh-nsum/README.md) merged via PR #12. Prefer public v38 for these four offline workflows. |
| Parameterized SciPy integration | User-supplied JSON in a bounded offline mount; six difficult log-mass and series cases verified against independent error bounds on the public pair. | [PR #16 fixture and receipt](lx-offline/parameterized-integration/README.md); 2.812 s offline, normal hosted project route not verified. |
| SciPy ODE | BDF real stiff system and complex ZVODE/Adams each passed on the same identified compact pair, in separate guests | Sources, runners and receipts merged via PR #2: [BDF](lx-offline/scipy-ode-bdf/README.md) and [ZVODE](lx-offline/scipy-zvode-adams/guest-receipt.json). The [public v38 recovery recipe](lx-offline/scipy-ode-bdf/RECOVERY.md) now reproduces the exact pair without private artifacts. These are not QuTiP acceptance. |
| SciPy HiGHS | Original SciPy LP/MILP; solved both the small reference and the 60-variable sparse allocation with exact integer gap 401/21. | [PR #13 source, storage checks and receipts](lx-offline/scipy-highs-milp/COLD-PUBLIC.md). Retained-workbench exact rebuild passed, 3.828 s offline for sparse solve. Fully cold native source rebuild and standalone `highspy` unverified. |
| QuTiP 5.2.0 | Genuine Qobj and legacy `sesolve` passed a compact offline WASI guest; extended cosine and phase observables passed independent checks. | [PR #18 fixture and receipts](lx-offline/qutip-public-sesolve/README.md), 3.801 s, 96 MiB cap. Follow the linked reconstruction evidence; not a cold rebuild or broad QuTiP/Sites claim. |
| LightGBM 4.6.0 | Genuine C API and bounded Python module `lx_lightgbm`. Public table: 273 training / 69 held-out rows, RMSE 431.309 vs 780.446 g. Fresh guest reloaded the identical model and reproduced predictions/leaf IDs. | [PR #19 build and evidence](../sites/l1/examples/lightgbm-python-booster/README.md). Serial numeric regression only; not the PyPI package, distributed execution, persistent Site file I/O or hosted verification. |
| meshio 5.3.5 | Original `Mesh`, `write`, `read` in a VTU-only source build; two compressed roundtrips and 45 values independently verified in offline WASI | [Recipe and receipt](lx-offline/meshio-vtu/README.md) merged via PR #7. This adds one newly evidenced legacy library; do not claim non-VTU formats, Linux-wheel equivalence or a Sites update. |
| scikit-fem + SciPy + meshio | Original Poisson workload: 81 nodes, 128 triangles; solve, write compressed binary VTU and independently recover the field. | [PR #14 source and receipt](lx-offline/skfem-poisson-vtu/README.md), 4.0065 s offline on archived bytes; public reconstruction not guest-tested. No persistent Sites job or file test. |
| h5netcdf + Pyfive | Original public read API on two compressed NetCDF4 fixtures, calibrated with NumPy and recovered through both the guest reader and an independent host netCDF-C decoder. | [PR #15 recipe and receipt](lx-offline/h5netcdf-calibration/README.md), 2.6655 s offline, 48 decoded values, two fixed-size chunk templates only; no general NetCDF writer, netCDF4-python, h5py or Sites coverage. |
| Compressed GeoTIFF | Genuine tifffile + Affine wrote and read three grids with DEFLATE, independently recovered by GDAL: 41 cells and georeferencing. | [PR #21 workflow and receipt](lx-offline/geotiff-deflate/README.md), 2.93 s offline; not a Rasterio package or Sites pass. |
| scikit-learn 1.6.1 | Original weighted GaussianNB fit/predict and dense Lloyd KMeans fit/predict/transform, including the original Linux KMeans fixture, passed two strict offline WASI guests. | [PR #17 recipes and evidence](lx-offline/sklearn-161/CLASSICAL.md): 4.74 s and 4.90 s, scoped source build with no full-wheel or Sites coverage. |

## Safe recovery

Use exact artifact hashes and independent receipts. A start without a terminal is unresolved, not permission to re-run. Save each accepted unit, exact next action, test command and limitation to main; intermediate binaries are not assumed to survive the cloud reset. Check actual branch ancestry and read back merged files. Keep current Sites unchanged unless the owner separately authorizes deployment. No CI or live Site results are implied by this document.
