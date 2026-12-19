# LX legacy operation crosswalk

This candidate ledger is separate from the immutable 114-distribution audit. The fixed four original Linux acceptance logs record 41 cases: 38 science or composed scientific workflows and three base isolation/expected-failure checks. The 38 v70 catalog entries are a **different set**, not a denominator or a replacement for the original 38.

- `legacy_execution_ledger.json`: original source and receipt paths/blob pins/line numbers, and reviewed evidence joins. Historic v70, local WASI, simulated storage and current L1 end-to-end are separate; missing joins are review tasks, not outages.
- `validate_legacy_ledger.py`: read-only schema/label verification. Optionally pass `--repo PATH` to independently resolve the original and reviewed main Git blobs locally (clone must already have the exact commits). This starts no guest, sends no requests, and never claims live hosting.
- Treat results with changed APIs, changed fixtures, or selected subsets separately. For a real Sites claim retain the exact serving and runtime pairing, one original request, observed successful terminal and independent oracle, same-job/attempt content digest from distinct reads, and no replay. Store actual user records privately.

Baseline main `30cf6fb154bb734a7587e5e155e3683c0fd720cc`; historical audit `6642c8e79d1040a3f85d75f7da77ebdff7ca397c`. At the pinned main snapshot above, the new SymPy candidate is workspace-only. In the integration batch, see [its saved terminal](../legacy-sympy-interval/wasi-terminal.json); that local WASI and simulated-retention result is not hosted Sites evidence.

## Evidence added after the pinned crosswalk

The fixed JSON remains a snapshot, not a current hosted coverage counter. The
following repository receipts were added afterward; no current L1
end-to-end evidence was added in this batch.

| Original case | New evidence | Still not established |
| --- | --- | --- |
| Dask synchronous sum | [Same Dask 2025.5.1 API and case](../legacy-dask-sync/README.md): real local WASI, NumPy 2.5.4, 100,000 elements, 13 chunks, sum 4,999,950,000. The original result read back after a simulated +24 h in mock storage without replay. | Deployed L1 admission, physical R2 or hosted retrieval. |
| PyWavelets db2 | [Exact upstream 1.8.0 C kernels](../legacy-db2-c-kernel/README.md) in standalone WebAssembly; 40 fixed coefficients matched the native reference. Pure-Python project transport is separate. | The original Python `pywt` package on LX, a compatible static link, or a hosted job. |
| Statsmodels OLS | [Original 0.14.5 source subset](../legacy-statsmodels-ols-exact-subset/README.md) passed eight comparisons on a separate public WASI donor through the individual OLS module. The v71 directory parser also accepted the pinned fixture in a mock. | Original top-level `statsmodels.api` on WASI, the current LX SciPy.stats closure, or formal hosted execution and retrieval. |

Later scoped receipts:

- [NetCDF4 fixed 3×4 data and format](../legacy-netcdf-grid-recovery/README.md):
  one real local WASI guest writes the exact values 0–11 as compressed Int32.
  A native reader checked all cells and an independent read on the mock R2
  path recovered the saved bytes. This is not the old `netCDF4.Dataset` API
  or a hosted job.
- [SALib 1.5.1 serial Sobol](../legacy-salib-sobol/README.md): the separate
  public WASI donor reproduced the old four indices over 2,048 evaluations
  with three documented compatibility edits. The evidence does not establish
  the deployed LX SciPy/QMC closure, hosted execution or stored-result recovery.

Use the [shared native build preflight](NATIVE-PREFLIGHT.md) before a cold
build. Do not change the pinned origin counts or hosted-evidence labels on the
basis of an import, diagnostic, alternate API, or mock-storage result.

## Local workflow and recovery diagnostics

- [Original three-level Poisson solve](../legacy-poisson-three-level/README.md):
  unmodified scikit-fem 11.0.0 computes the original 81, 289 and 1,089 DOF
  case in one real local WASI guest, with independent numerical verification
  and a same-result read after a simulated 24 hours. The public compact
  ZIP and in-process storage are not deployed L1 evidence.
- [Lost acknowledgement and result lookup](../legacy-v71-ack-recovery/README.md):
  exact v71 source consumes the fixed SciPy/pandas project (PR #178) in a
  local storage/callback simulation. Original request and attempt IDs recover
  the archived output twice, including after a simulated 72 hours, with no
  real guest or resubmission. This is not a full Worker artifact or hosted
  recovery certification.
- [OLS diagnostic on a separate public V8 donor](../legacy-statsmodels-ols-v8-memory/README.md):
  the same entry and data pass at the comparison cap of 192 MiB and fail
  during SciPy import at 96 MiB. This is not the deployed LX ABI, meter, old
  `statsmodels.api`, or a claim about LX memory consumption.
- [Expected failure](../legacy-expected-failure/README.md): a separate local
  infrastructure check observes the original ValueError and terminal stop;
  a lower fuel limit stops before the exception. Neither result counts
  toward the 38 scientific workflows.

## Named output, common native work, and additional crosswalk links

- [Original meshio triangle as a named VTU](../legacy-meshio-named-vtu/README.md):
  one real local guest used the original 5.3.5 VTU-only source profile and
  the same old numerical inputs. An independent decoder checked all 17
  scalars; the 955 bytes were read back from a mock store on the same job
  before and after a simulated 24 hours. This upgrades local recovery
  evidence for an existing case, not the number of original cases.
- [Original HiGHS numeric conditions](../legacy-highs-source-and-donor/README.md):
  original `highspy` 1.10.0 native and numeric equivalence with a different
  SciPy-vendored 1.12.0 WASI interface. Model coefficients and upper bound
  are read back, with an opposite-cost contrast that reaches the upper
  bound. The earlier altered model is explicitly excluded, and the original
  `highspy` interface and hosted recovery are not established on LX.
- [Shared SciPy native build gates](../scipy-shared-native-gates/README.md):
  a mixed local runtime ran six genuine special-function tests; seven
  C/C++ inputs were generated but not target-compiled or linked. The 19
  ndimage source pins are an inventory, not a usable extension.
- [Tree SHAP offline](../sklearn-161/FOREST.md) uses the scoped genuine
  scikit-learn 1.6.1 and SHAP 0.47.2 APIs and reproduces the original
  attribution fixture on 16 of the 24 query rows. The independent checker,
  not the guest, runs without SHAP. This was an existing distinct local pair.
- [Standalone HDBSCAN](../sklearn-161/hdbscan-job/terminal.json) already has
  saved local WASI evidence on the original seed-8 96×2 data: 3 clusters,
  no noise, ARI 1. Its genuine 0.8.40 precomputed/generic route is not the
  original default Euclidean Borůvka/KDTree path or the UMAP combination.
- [ASE Cu fcc EMT fixed fixture](https://github.com/Unjuno/Lx/blob/ef673b7a5298699e452f434823231b21d6b450c5/sites/l1/examples/catalog-v70-38.json)
  has a historical v70 four-atom acceptance record. The same 1,008,949-byte
  closure was reconstructed from the official 3.25.0 wheel and all 76 files
  checked by a local v71 source parser mock, with zero guests. The current
  site's storage and job/result retrieval have not been proven.

## Original HDF5/PyAMG and static input checks

- [Original gzip HDF5 case on separate Pyodide](../legacy-hdf5-pyodide/README.md):
  genuine h5py 3.13.0 wrote dataset `x` of shape 3×4 with values 0–11 and
  DEFLATE level 4; a native HDF5 reader independently checked the 4,049-byte
  exported file. The standalone Emscripten guest had a signed Int32 default
  and a separate in-memory filesystem. No deployed LX or authenticated
  retrieval is established.
- [Original PyAMG 5.3.0 case](../legacy-pyamg-poisson-native/README.md):
  the original native package solved the 4,096-element grid. The saved
  solution met the old thresholds under an independent stencil calculation.
  Native success is not a WASI C++/NumPy/SciPy ABI link or hosted recovery.
- [Static input contracts](../legacy-static-input-contracts/README.md):
  four original equations, bounds or input grids are checked against pinned
  source before a comparison. Nine variants are refused; no candidate or
  old Python program is executed. Static matching is not proof of execution
  or semantic equivalence.
