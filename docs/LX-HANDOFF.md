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
| SciPy ODE | BDF real stiff system and complex ZVODE/Adams each passed on the same identified compact pair, in separate guests | Sources, runners and receipts merged via PR #2: [BDF](lx-offline/scipy-ode-bdf/README.md) and [ZVODE](lx-offline/scipy-zvode-adams/guest-receipt.json). The [public v38 recovery recipe](lx-offline/scipy-ode-bdf/RECOVERY.md) now reproduces the exact pair without private artifacts. These are not QuTiP acceptance. |
| SciPy HiGHS | Offline MILP and continuous control both solved on the original SciPy API: −6 at (2,0) and −20/3 at (4/3,4/3), one WASI instance | [User-facing offline recipe, test/oracle and receipt](lx-offline/scipy-highs-milp/README.md) merged via PR #4. Recipe points to the verified overlay and registration inputs. Exact retained binaries required; no standalone `highspy`. Use the [optimization profile selector](lx-offline/optimization/README.md) to choose and verify the distinct LP/MILP/convex profiles without running a solver. |
| QuTiP | Separate `dispatch` and `convert` object compiles; `reshape` held pending dependency/link review; public C-order BLAS test prepared, unrun | Use the [pinned one-session reconstruction recipe](lx-offline/qutip-compact/README.md) from PR #5. Run the strong-definition audit before linking, and run the public Qobj test only after genuine startup admission; the script itself does not prove QuTiP runs. |
| LightGBM 4.6.0 | Genuine Booster C API learned two different trees from different labels; prediction and in-memory serialization/reload passed two offline WASI guests. | [PR #11 source build and acceptance](../sites/l1/examples/lightgbm-serial-booster/README.md) merged. One-thread WASIp1 boundary; no Python package import, persistent model-file test, distributed support, or Sites deployment. |
| meshio 5.3.5 | Original `Mesh`, `write`, `read` in a VTU-only source build; two compressed roundtrips and 45 values independently verified in offline WASI | [Recipe and receipt](lx-offline/meshio-vtu/README.md) merged via PR #7. This adds one newly evidenced legacy library; do not claim non-VTU formats, Linux-wheel equivalence or a Sites update. |
| scikit-fem + SciPy + meshio | Original Poisson workload: 81 nodes, 128 triangles; solve, write compressed binary VTU and independently recover the field. | [PR #14 source and receipt](lx-offline/skfem-poisson-vtu/README.md), 4.0065 s offline on archived bytes; public reconstruction not guest-tested. No persistent Sites job or file test. |
| h5netcdf + Pyfive | Original public read API on two compressed NetCDF4 fixtures, calibrated with NumPy and recovered through both the guest reader and an independent host netCDF-C decoder. | [PR #15 recipe and receipt](lx-offline/h5netcdf-calibration/README.md), 2.6655 s offline, 48 decoded values, two fixed-size chunk templates only; no general NetCDF writer, netCDF4-python, h5py or Sites coverage. |
| scikit-learn 1.6.1 | Original weighted GaussianNB fit/predict and dense Lloyd KMeans fit/predict/transform, including the original Linux KMeans fixture, passed two strict offline WASI guests. | [PR #17 recipes and evidence](lx-offline/sklearn-161/CLASSICAL.md): 4.74 s and 4.90 s, scoped source build with no full-wheel or Sites coverage. |

## Safe recovery

Use exact artifact hashes and independent receipts. A start without a terminal is unresolved, not permission to re-run. Save each accepted unit, exact next action, test command and limitation to main; intermediate binaries are not assumed to survive the cloud reset. Check actual branch ancestry and read back merged files. Keep current Sites unchanged unless the owner separately authorizes deployment. No CI or live Site results are implied by this document.
