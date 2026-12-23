# LX legacy operation crosswalk

This candidate ledger is separate from the immutable 114-distribution audit. The fixed four original Linux acceptance logs record 41 cases: 38 science or composed scientific workflows and three base isolation/expected-failure checks. The 38 v70 catalog entries are a **different set**, not a denominator or a replacement for the original 38.

- `legacy_execution_ledger.json`: original source and receipt paths/blob pins/line numbers, and reviewed evidence joins. Historic v70, local WASI, simulated storage and current L1 end-to-end are separate; missing joins are review tasks, not outages.
- `validate_legacy_ledger.py`: read-only schema/label verification. Optionally pass `--repo PATH` to independently resolve the original and reviewed main Git blobs locally (clone must already have the exact commits). This starts no guest, sends no requests, and never claims live hosting.
- Treat results with changed APIs, changed fixtures, or selected subsets separately. For a real Sites claim retain the exact serving and runtime pairing, one original request, observed successful terminal and independent oracle, same-job/attempt content digest from distinct reads, and no replay. Store actual user records privately.

Baseline main `30cf6fb154bb734a7587e5e155e3683c0fd720cc`; historical audit `6642c8e79d1040a3f85d75f7da77ebdff7ca397c`. At the pinned main snapshot above, the new SymPy candidate is workspace-only. In the integration batch, see [its saved terminal](../legacy-sympy-interval/wasi-terminal.json); that local WASI and simulated-retention result is not hosted Sites evidence.

## GitHub CI evidence after the fixed snapshot (#192)

[PR #192](https://github.com/Unjuno/Lx/pull/192) merged as
[`82e9250dacf5a05a0dcf10ee89685a5fa87ef8a7`](https://github.com/Unjuno/Lx/commit/82e9250dacf5a05a0dcf10ee89685a5fa87ef8a7).
[Actions run 50507111362, job 155843024639](https://github.com/Unjuno/Lx/actions/runs/50507111362/job/155843024639)
succeeded on `880a07ef66d159fbab9d81fb0e1783aef46c2b9c`. That tested commit and the
merged commit have the same Git tree, `c3c8d4a8fd57c5f492222cb9e287305b5a7315b2`.
This is not a claim that CI ran on Sites or on the merge commit itself.

| Original ledger row | New independently checked evidence | Still not proven |
| --- | --- | --- |
| `base/numpy-scipy-pandas` | Step 9 rebuilt the public v59 artifacts, ran fixed #178 **once** in a fresh local WASI guest, and independently checked two archive-only reads of the **same saved result on the GitHub runner's disk**. The 384-byte stdout SHA-256 is `028b3221c8bd8f81ee4dde584c0421f720cfde4e3ca3a928ed13ef2319ec93c1`, with solution `[2,3]`, groups `a=3,b=4`, maximum residual `13/5000000000000000`, and `437,077,933` fuel. | Deployed v71 byte/binding identity, Sites execution, and hosted saved-result retrieval. |
| `engineering/control` | Step 10 rechecked the **saved Linux** Control 0.10.2 original case and negative-gain contrast: 101 response points each (202 total); seven verifier tests passed. | No new Control computation in CI, no Control WASI in this run, no LX result recovery. |

The earlier saved v59 capture was also read independently in step 9 with **zero
new guests**; its `437,136,935` fuel belongs to that capture, not the fresh run.
The new `github_ci_evidence` fields join existing case IDs and preserve the 38
scientific / 3 isolation denominator, the historical evidence and the current
formal v71 field. A candidate is not added here until its main merge and
corresponding evidence are confirmed.

## Additional GitHub CI evidence (#193–#195)

Each successful PR run is tied to its merged main commit by an identical Git
tree, rather than by assuming the PR and merge commit IDs are the same.
The ledger records the full tested and merged IDs and the workflow blob pins.

| PR and merged source | Successful run / job |
| --- | --- |
| [#193](https://github.com/Unjuno/Lx/pull/193) / [`2e74e1e9`](https://github.com/Unjuno/Lx/commit/2e74e1e98e3363b30afa9d9dcef776fcba63ea8c) | [50511235430 / 155855798366](https://github.com/Unjuno/Lx/actions/runs/50511235430/job/155855798366) |
| [#194](https://github.com/Unjuno/Lx/pull/194) / [`75afc779`](https://github.com/Unjuno/Lx/commit/75afc779b8094aed16acfb1089f9704019b49f6a) | [50511650793 / 155857056223](https://github.com/Unjuno/Lx/actions/runs/50511650793/job/155857056223) |
| [#195](https://github.com/Unjuno/Lx/pull/195) / [`29b31e85`](https://github.com/Unjuno/Lx/commit/29b31e85896513c1626dc973d129387ec12559c2) | [50511780256 / 155857459158](https://github.com/Unjuno/Lx/actions/runs/50511780256/job/155857459158) |

| Original ledger row | Reproduced or rechecked in GitHub CI | Not demonstrated by this record |
| --- | --- | --- |
| `base/sympy` (#193) | Original #187 calculation in a **fresh public v59 WASI guest once**, exact rational `1/3`, 147 canonical bytes (SHA-256 `59a063c1d715a9243913ef6e4636f4a27f50907928aa3a747ee7033f28147652`). Two archive-only reads of one saved attempt on CI disk; missing archive refused. | Deployed named-output FD, actual Sites or hosted storage. This is the same old integral, not another legacy case. |
| `base/namespace-readonly-input` (#194) | First of two fresh local v59 guests: selected bytes `42`, denied write, unchanged file and original dataset. | Linux path/host isolation, network namespace, CUDA environment and writable temporary file. |
| `base/scratch-isolated` (#194) | Second fresh guest has its own workspace snapshot and cannot read the prior dataset's mount. The source handler used simulated object storage. | The old Linux `/tmp` scratch-cleanup test or deployed LX storage. |
| `base/expected-failure` (#194) | Rechecked previously captured stopped `ValueError: fixed expected failure`, exit 1, and its mock-retention proof. The earlier exit 124 is separately labelled. **Zero fresh guests** for this recheck. | A new compute run, successful science or hosted archive read. |
| `engineering/meshio` (#195) | Original single triangle in **one fresh public v59 guest**, genuine pinned 5.3.5 VTU source with NumPy 2.5.4. Two reads of the same CI-disk archive, 955 bytes (SHA-256 `db4b592e1e0a1495488bf5cf146636ca281dd9480dc5b020432b4fd98cbe55bd`); five arrays / 17 values, three vertices, one triangle, temperature sum 6 checked independently. | Deployed named-output FD, package-wide support or any hosted retention. |

Follow-up CI jobs also exercised earlier workflows; they do not count as
additional legacy cases here. This adds five distinct rows of scoped evidence
(three infrastructure controls and two scientific cases), not five migrations.
The 38+3 denominator and the current formal v71 status remain unchanged.

## Additional GitHub CI FEM evidence (#196 and #197)

Both successful PR jobs are pinned to their merged main commits by equal Git
trees. These are distinct original scientific rows, not variants counted twice.

| Original case | Fresh local result and readback | Not demonstrated |
| --- | --- | --- |
| `engineering/poisson-fem` | [#196](https://github.com/Unjuno/Lx/pull/196) / [main `37a315ae`](https://github.com/Unjuno/Lx/commit/37a315aef417ed9a7649b46819decc998d0c7ec1) / [CI job 155860204205](https://github.com/Unjuno/Lx/actions/runs/50512668364/job/155860204205). One genuine public v59 WASI guest and two reads of its saved same-attempt local disk archive. Original three refinements: 81, 289 and 1,089 DOFs; nine points and two convergence ratios independently checked. stdout SHA-256 `44160a5363f9c13e716a9f821a220abb5061dc98218472eee227519fc9991e89`; 468,505,146 fuel. | Hosted archive or Sites execution. The passing rerun of this same fixture in #197 is not another case. |
| `engineering/portable-fem` | [#197](https://github.com/Unjuno/Lx/pull/197) / [main `69820b5a`](https://github.com/Unjuno/Lx/commit/69820b5a5ed12fe3c8bbfc4d650032682ac7bbca) / [CI job 155860873343](https://github.com/Unjuno/Lx/actions/runs/50512883339/job/155860873343). The original refinement-3, amplitude-2 probe ran once in a fresh public v59 WASI guest: 81 points, 128 triangles, 49 free DOFs. Two reads of its same local disk archive independently checked the FEM metrics and compressed VTU in one stdout record. Decoded VTU SHA-256 `f25a7e687de8a4fde7ba23b811a0516e3b4c2e094a89cedd5530a1e48ace5449`; 474,377,143 fuel. | Not the #189 named metrics/field pair or later heat-flux case. Named output FD, real storage binding and Sites were not exercised. |

For portable FEM, [v35](../skfem-poisson-vtu/receipts/terminal.json) is a
**separate historical capture** (421,485,481 fuel). Its matching stdout hash
does not prove a new execution. The optional `published-wasi-readback` mode
uses deterministic **synthetic local job/attempt IDs** under its own mode label
and runs no new guest. The CI observation above was instead `public-v59-wasi`;
its local IDs are also synthetic and correspond to a different archive identity.
No historical mode was needed to pass #197 and neither mode is a deployed ID.

## Additional GitHub CI evidence (#200, #201, #203, #204)

Each case below ran once in a fresh local WASI guest and passed two independent
reads of that one attempt's saved result on CI disk. The separate local archive
identifiers, results and artifact pins are in the JSON. No named output FD,
deployed binding, hosted result retention or Sites call was tested.

| Original case | Fresh computation and scope |
| --- | --- |
| `science-plus/ase` | [#200 CI](https://github.com/Unjuno/Lx/actions/runs/50515861903/job/155870072535), main `cb16f18b`: original ASE 3.25.0 Cu cubic FCC/EMT at 3.6 Å, 4 atoms, 78 periodic neighbors per atom, energy −0.02675507 eV, zero maximum force. The read-only ASE fixture loader is derived from v68 for CI; this is not the earlier two primitive-cell examples or hosted v70 capture. |
| `engineering/dask` | [#201 CI](https://github.com/Unjuno/Lx/actions/runs/50516721565/job/155872769513), main `879b207e`: original Dask 2025.5.1 synchronous int64 sum, 100,000 records in 13 chunks, sum 4,999,950,000. LX NumPy 2.5.4 differs from old Linux 2.2.6. The distinct v68-derived read-only Dask fixture loader is CI-only; ordinary v59 dependency admission is still not proven and the older mock-bucket capture is separate. |
| `engineering/control` | [#203 CI](https://github.com/Unjuno/Lx/actions/runs/50518672726/job/155878862147), main `6adb73f0`: genuine scoped Control 0.10.2 original continuous step, 101 points, final value 0.9932620530009145 and maximum error 3.92e−16 or less against the analytical solution. The v59 Project used an authentic SciPy `tf2ss` source sidecar and the native matrix exponential. FITPACK/DIERCKX interpolation was not used; the negative-gain **saved Linux** verification above is not a new WASI run. |
| `base/optuna` | [#204 CI](https://github.com/Unjuno/Lx/actions/runs/50519451117/job/155881290062), main `da351576`: original Optuna 4.3.0 GridSampler seed 4, four trials in order `[0,1,3,2]`, best `x=2`, loss 0. The fixed read-only loader derives from v68 and uses the original compact Python ZIP. The fresh result matches the earlier local capture's bytes; no replay or additional Optuna candidate was included. |

For #200, #201 and #204, the actual PR CI checkout and merge have identical Git
trees. #203's trees differ only by the four files added for #202's independent
PyWavelets compiler job. The archived Control workflow and its dependencies
are unchanged; #202 is not a scientific run. These receipts bring fresh local
WASI with CI-disk readback to nine of the 38 original scientific cases, not nine
official LX cases. The three non-science rows stay separate.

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
- [`engineering/salib`](../legacy-salib-sobol/README.md): the existing
  [separate public WASI evidence](../legacy-salib-sobol/public-wasi-evidence.json)
  covers the original two uniform variables, seed 8, 512 base samples, and
  no second-order terms. All four first- and total-order indices over 2,048
  evaluations met the legacy `0.04` absolute criterion (maximum error
  `2.243885e-5` from analytical ratios). SALib 1.5.1 retains the numerical
  path with three documented compatibility edits. This is a README note,
  not a machine-ledger join, deployed LX QMC, or stored-result recovery.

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
- [`analysis/shap-tree`](../sklearn-161/FOREST.md): the existing local WASI
  result uses genuine scikit-learn 1.6.1 and SHAP 0.47.2. Its
  [saved terminal](../sklearn-161/forest-api/terminal.json) covers all 16
  legacy explanation rows, with 48 finite contributions, maximum additivity
  error `7.11e-15` (legacy limit `1e-8`), and top feature `0`. The eight
  extra held-out rows were predictions only. This links prior local science;
  no new run, CI result, named readback, or hosted v71 claim is added.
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

## Observed hosted stock results for two original cases (2026-12-23 UTC)

The existing owner-only LX stock route completed one genuine job for each
case below. Two independent reads of each job's **same archived binary
artifact** returned identical, complete contents; neither read
started another execution. The checks applied to the original cases, not
to a changed fixture or a new count of legacy cases. Elapsed is the server's
recorded start-to-terminal interval, excluding queue time and result reads.

| Original case and source | Independently checked result | Reported runtime and execution elapsed | Saved artifact |
| --- | --- | --- | --- |
| `base/sympy` ([L22](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L22)) | The exact integral of `x*x` over `[0,1]` is the reduced rational `1/3`. | CPython 3.15.2, SymPy 1.14.0; 8.642 s. | 122 bytes, two identical archived readbacks. |
| `engineering/poisson-fem` ([L15–L37](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L15-L37)) | Refinements 3/4/5 give 81/289/1,089 DOFs and 961 free rows on the finest mesh. The L2 errors are approximately `0.02113367`, `0.005377490` and `0.001350440`; ratios `3.930` and `3.982`, maximum free-row relative residual `3.293e-14`. The original limits passed. | CPython 3.15.2, NumPy 2.5.4, SciPy 1.18.1, scikit-fem 11.0.0; 8.314 s. | 429 bytes, two identical archived readbacks. |

These are hosted stock observations for these two cases, separate from the
earlier local WASI and CI-disk records. Poisson used SciPy 1.18.1, not the
legacy SciPy 1.15.3 build. This text does not establish package-wide coverage,
long-term retention, or admission to the fixed JSON snapshot. This summary
omits private record identifiers and the validator's runtime/output digest
pair. The JSON `current_v71_hosted_evidence` fields and the original 38+3
case census are unchanged.
