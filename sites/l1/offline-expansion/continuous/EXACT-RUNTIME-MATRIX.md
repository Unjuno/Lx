# LX offline workflow compatibility: exact runtime pairs

Evidence snapshot: [8b799f88ef2001baf7cfcf63fcc9d6b44758a4eb](https://github.com/Unjuno/Lx/tree/8b799f88ef2001baf7cfcf63fcc9d6b44758a4eb), supplementing [the archived workflow handoff](./WORKFLOW-HANDOFF.md). “Pass” means the linked fixed workflow ran successfully in a **local WASI guest** unless explicitly marked otherwise. Sharing a pair means the two binaries match, not that tests shared a guest, dependency mount, or deployment. A successful substitute is not execution of the legacy package. This review reread the checked-in evidence; it did not start a guest, contact Sites, or run hosted CI.

## Compact ODE profile: two separately executed original APIs

Both work trees below run SciPy 1.18.1 on the **same pinned, unchanged** WASM/stdlib pair; neither requires a new Python overlay. They are two separate one-instance guests, not a single combined run.

| Workflow | How to start the verified recipe | Confirmation |
| --- | --- | --- |
| Stiff real system with constant dense Jacobian | Use [BDF fixture and runner](scipy-ode-bdf/README.md), which calls `solve_ivp(method="BDF")`. | [15 analytic checks, 28 LU factorizations](scipy-ode-bdf/guest-receipt.json) |
| Complex two-state evolution | Use [ZVODE fixture](scipy-zvode-adams/fixture.py) and [runner](scipy-zvode-adams/run_once.mjs), same CLI as BDF with the corresponding fixture/oracle. | [20 complex component checks plus 5 norm checks](scipy-zvode-adams/guest-receipt.json) |

Pair: WASM `fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096`, decoded stdlib `ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db`. The runners authenticate the loader and inputs, create an exclusive start journal, and stop rather than retry ambiguous attempts. The text files do not ship runtime bytes. This confirms use on the identified offline profile, not a new library, QuTiP import, current Sites validation, or a production update.

## New native acceptance

| Fixed workflow | Pair | Observed result / scope | Record |
| --- | --- | --- | --- |
| scikit-learn KMeans fit **and** predict | **K** | Actual scoped scikit-learn 1.9.1, built-in Lloyd on four old points, seed 3; centers `[[0,0.5],[10,10.5]]`, fit/predict labels `[0,0,1,1]`, inertia 1; 568,377,476 fuel. No distribution metadata, legacy-wheel, or general sklearn claim. | [terminal](../native-kmeans/reviewed-fit/kmeans-reviewed-fit-terminal.json) |
| SciPy HiGHS fixed LP | **S** | SciPy 1.18.1 `linprog(method="highs")`, HiGHS 1.12.0; `x=[3,0]`, objective 3, status 0; 435,944,636 fuel. No standalone `highspy` or MILP. | [terminal](../native-linprog/fft-acceptance/lp-result.log) |
| SciPy FFT + inverse, complex and real | **S** | Actual built-in duccfft, complex n=7 and real n=7/8, one worker; independent 80-decimal DFT maximum error below 2e-15; 337,029,668 fuel. The three FFT cases share one guest. | [terminal](../native-linprog/fft-probe/fft-result.json), [oracle](../native-linprog/fft-probe/oracle-comparison.json) |
| SciPy HiGHS LP terminal statuses | **S** | Optimal/infeasible/unbounded = 0/2/3, independent rational certificates; 436,432,563 fuel. The three status cases share one guest, separate from the other two S rows. | [terminal](../native-linprog/status-probe/highs-status-result.json), [oracle](../native-linprog/status-probe/certificate-comparison.json) |
| SciPy 3D cKDTree | **T** | Actual `scipy.spatial.cKDTree`, seven 3D points / three queries, including top-k boundary ties; independent maximum absolute error 5.0175e-17; 310,850,947 fuel. Valid sets, not tie ordering. One added 110-byte export file; the earlier 2D case was not replayed or reconciled. | [terminal](../native-scipy/ckdtree-new-3d/knn-3d-result.json), [package delta](../native-scipy/ckdtree-new-3d/package-evidence.json) |
| Combined SciPy HiGHS LP, complex FFT + inverse, and cKDTree | **T** | **Three operations in one guest.** LP $x\simeq(3,2)$, objective −13; FFT matches independent DFT and round-trip exactly; 2D kNN sets and distances match the independent oracle. Max LP/FFT/kNN errors 5.33e−15/0/1.69e−16; 436,479,415 fuel; 16.237 s local. Different LP/FFT fixtures from the S tests. | [terminal](../native-scipy/combined-native/combined-result.json), [oracle](../native-scipy/combined-native/oracle-comparison.json) |
| SciPy linear interpolation | **I** | Actual SciPy 1.18.1 `interp1d(kind="linear")`: unsorted input, eight exact expected values, asymmetric fill and two one-ULP out-of-range rejections; 376,378,402 fuel; 4.957 s local. Fresh scoped case; other interpolation modes and earlier unresolved run not accepted. | [terminal](../scipy-interp/metered-linear-acceptance/guest-terminal.json), [binary evidence](../scipy-interp/metered-linear-acceptance/metered-static.json) |

The seven terminal records each show one guest, exit 0, no trap, empty stderr, and fuel under the 650M cap. The 96 MiB value is the **configured cap**, not peak usage. The three S rows passed separately on the **same** pair. T shares the S binary but changes the ZIP. T has its **own** combined proof; the complete S FFT n=7/8 and LP status suite were not rerun in T's combined guest. K and I each use distinct binaries and ZIPs.

## Earlier fixed workflows

Near-identical runs are grouped below for lookup, not combined acceptance. “+ bundle” denotes separately mounted input, not a change to the base ZIP; the listed recipes pin its exact digest.

| Pair | Checked scope | Evidence and boundaries |
| --- | --- | --- |
| **A** | 101-point control step; 81/1089-DOF FEM convergence; 64×64 Poisson; 100k sum in 13 chunks; exact + noisy OLS; 2,048-evaluation continuous sensitivity | [Step](../../examples/legacy-first-order-step/offline-wasi-evidence.json), [FEM](../../examples/legacy-poisson-convergence/offline-wasi-evidence.json), [Poisson](../../examples/legacy-poisson64/offline-wasi-evidence.json), [sum](../../examples/legacy-chunk-sum/archived-wasi.json), [OLS](../../examples/legacy-ols/archived-wasi.json), [sensitivity](../../examples/continuous-sensitivity/archived-wasi.json). FEM's 289-DOF row is a **separate retained v70** result. These are not proof of the old control/PyAMG/Dask/Statsmodels/SALib APIs or original Sobol sampler. |
| **A** | GeoTIFF 16 signed values, EPSG:4326, first center (10.25,19.75); two compressed NetCDF4 writes of signed 3×4 int32 grids (sums 66 and 132480) | [TIFF guest](../../examples/legacy-geotiff/archived-wasi.json), [independent GDAL read](../../examples/legacy-geotiff/gdal-verification.json), [NetCDF writer](../../examples/legacy-netcdf/archived-wasi.json), [C/HDF5 readback](../../examples/legacy-netcdf/README.md). Fixed schemas, no old native Rasterio/netCDF4 API; host reader does not count as a guest. |
| **A + CMA-ES bundle** | cmaes 0.13.1, seed 23, two exact archived replays, optimum gap 4.29e-7 | [Result](../bulk-intake/cmaes-seeded-replay/README.md), [base verifier](https://github.com/Unjuno/Lx/blob/264763f76943dd7d9b805a05a9b2c4278458a63f/sites/l1/examples/cmaes-calibration/verify_legacy_wasi.mjs), [dependency pin](../bulk-intake/cmaes-seeded-replay/verify_seeded_replay.mjs). No other seeds or cross-runtime determinism. |
| **V** | ASCII VTU, compressed binary VTU read, compressed VTU write; scoped SymPy 1.14.0 polynomial/integral/80-digit root | [ASCII](../vtu/wasi-acceptance.json), [read](../vtu/binary-wasi-acceptance.json), [write](../vtu/binary-write-wasi-acceptance.json), [SymPy](../bulk-intake/symbolic-acceptance/README.md). Separate guests; no arbitrary VTK/meshio or full SymPy API. Missing symbolic dependency was a separate negative case. |
| **V + separate bundles** | Patsy 1.0.2 fixed formula; Munkres 1.1.4 square/tall/wide assignments; PyYAML 6.0.4 safe config; ImageIO/tifffile numeric TIFF; seven-package symbolic join | [Patsy verifier](../bulk-intake/patsy-legacy-matrix/verify.mjs), [Munkres](../bulk-intake/munkres-legacy-assignment/verify.mjs), [PyYAML](../bulk-intake/pyyaml-legacy-roundtrip/verify.mjs), [TIFF](../bulk-intake/imageio-tiff/verify_archived_wasi.mjs), [join](../bulk-intake/logic-stack/verify_archived_wasi.mjs). Only the symbolic join tests these seven source components together; the TIFF case uses both TIFF bundles together. No product-wide or Linux wheel compatibility. |
| **V-X** | Typed XLSX round-trip; preserves LX/42 and adds sum 6 / gradient [2,4,6]; malformed spreadsheet rejected | [terminal](../xlsx/wasi-acceptance-final.json). Fixed workbook, no general openpyxl writer or hosted artifact transport. |
| **V-N** | Compressed NetCDF4 read (fixed regenerated signed int32 3×4, zlib, values 0–11) | [terminal](../netcdf4/wasi-acceptance.json). This is **not** the A writer runtime; guest-to-guest read-after-write on one pair and generic HDF5/netCDF4 remain unproven. |
| **A-Tables** | xarray labeled groupby [[18,6],[15,18]]; pandas 3.1.0 ordered left join and nullable grouping, in separate jobs | [xarray](../xarray/xarray-wasi-acceptance.json), [pandas](../pandas-table/pandas-wasi-acceptance.json). Different Python ZIP from A; no real mmap, Parquet, Arrow, or old pandas wheel. |
| **V-G** | NetworkX 3.7 shortest path = 3 and unreachable rejection | [verifier](../bulk-intake/networkx-legacy-path/verify.mjs), [result](../bulk-intake/networkx-legacy-path/README.md). Uses existing scoped lazy bz2 patch; no alternate backends. |
| **Sparse** | Actual SciPy SuperLU solve after COO → CSR, `[1,2,-1,3]`, residual 3.55e-15 | [verifier](../scipy-sparse/verify_sparse_wasi.mjs), [result](../scipy-sparse/README.md). `use_umfpack=False`; not the S or T native pair. |

## Exact pair registry

Raw/decompressed WASM and Python ZIP SHA-256, not gzip/archive-of-archive hashes. Archive names alone are not identities.

| Pair | WASM SHA-256 | Python ZIP SHA-256 |
| --- | --- | --- |
| K | `0dbcff23143643751e658dc87a10aa9f998667e7c7644a226de20903072a0819` | `12b6144deae974f6a89187b250455fdf76fb45093639d92ce83692579246decf` |
| S | `57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7` | `0de7855f5eee7fd9ea4c7bdefccd970d0a3b60b53079126ffdcfaf61b81a752d` |
| T | S WASM | `17e4ab661d118734e07537a1113f74bebb1fdeaa1f06d87e392cfe861e48a79e` |
| I | `f24ffd11ca110521150101e81823a6305943456e2765ff49b4d1262e7aa468c7` | `5b5769f8f255cb6ee2cf6ac0c07be4dea0220958cbf6ced6bb93acab5dc3e295` |
| A | `03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652` | `b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1` |
| V | `ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f` | `6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276` |
| V-X | V WASM | `c49f9af89766a5d5a7705414110f8cba8f1262df83ccc333a0bc8ed0d8f8221b` |
| V-N | V WASM | `ddc2d57a498082cea15ac3ae46e1954889d18bc367d0cf18024e011cb28bd3ba` |
| A-Tables | A WASM | `af6ae2865ca2a7ccde7400435ce62a387b7cf12ffe3c9b265166ac1ddc92437b` |
| V-G | V WASM | `a6d036aba55ba3b02d0d2ecfc75b28c97bddf70dc0aa87d47d539a0b61bb8e37` |
| Sparse | `bb878c60818deec9fc1fccbba1879b1a72ace341633ad28131740086095d2066` | `1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362` |

## Remaining integration gates

1. **No common fully qualified runtime.** To ship a unified pair, freeze that pair and runner, demonstrate closure after overlay composition, rerun each affected workflow there, and test a real cross-profile exchange. T already proves three SciPy operations together, not one package covering all workflows. To retain separate profiles instead, route by explicit pair identity and prove artifact exchange between them. Either path must preserve unrelated files and distinguish fresh jobs from unresolved old jobs.
2. **Separate failure and diagnostic records.** The [unoverlaid original v59 KMeans guest](../native-kmeans/python-closure/verified-v59-original-fit-terminal.json) exited 1 during import, before fit. The [prior LP relink](../native-linprog/relink/lp-result-v2.log) also failed import. Neither became a pass retroactively. The earlier [interpolation narrow link](../scipy-interp/narrow-link/evidence-static.json) was unmetered/static-only; I is the separate accepted metered binary. Prior interrupted cKDTree/interpolation jobs remain unknown. A [Student-t lower-level control](../bulk-intake/scipy-confidence-boundary/README.md) is not `scipy.stats`; [MILP diagnostic](../bulk-intake/scipy-stats-native-frontier/evidence-optimize.json) lacked native `_highspy._core` and is not a successful MILP solve.
3. **Runtime and deployment are separate.** [Exact VTU reconstruction](../vtu/runtime-recovery/REBUILD.md) still requires exact archive inputs. Local receipts do not certify a current L1 version, agent transport/data preservation, hosted time/memory, or 114-distribution Linux parity. In particular I's local metered binary is exactly 33,695,738 B; that is not a hosted transport or capacity measurement.
