# LX legacy migration — verified handoff

Use this index to select the next test. Evidence here is **offline archived
WASI**, not the live LX v71 build. A numerical substitute is not an
installation or full API compatibility result. All links are versioned
with this checkout.

| Workflow | Fixed input → expected result | Measured evidence | Not established |
| --- | --- | --- | --- |
| Control step | 1/(s+1), 0–5 s, 101 samples → 1−exp(−t), error ≤1e−10 | [101 complete samples](../../examples/legacy-first-order-step/offline-wasi-evidence.json); independent error ≤1.17e−16 | Original control package in LX |
| Finite elements | 81/289/1089 DOF → fine L² < .002, ratios > 3.3 | [New 81/1089 runs](../../examples/legacy-poisson-convergence/offline-wasi-evidence.json), fine .00135044; 289 is separately reused v70 evidence | Same-runtime three-grid run; original package on new sizes |
| 64×64 Poisson | Original 32,768-byte RHS → relative residual <1e−9, maximum error <1e−7 | [Guest receipt](../../examples/legacy-poisson64/offline-wasi-evidence.json): 9.82e−15 / 7.77e−15 | Original PyAMG API |
| Sparse direct solve | 15 COO terms → 13 CSR coordinates → 12 nonzero entries; solution `[1,2,-1,3]` | [Archived SciPy SuperLU result](../scipy-sparse/README.md), independent exact oracle; maximum absolute residual 3.55e−15 | UMFPACK, historical SciPy wheel or broad FEM claims |
| Chunked sum | 100,000 integers in 13 chunks → 4,999,950,000, reject missing/duplicate | [Exact recovered output](../../examples/legacy-chunk-sum/archived-wasi.json) | Dask API or cross-job restart |
| Regression | Six linear points → [1,2], R² 1; one independent noisy case | [OLS](../../examples/legacy-ols/archived-wasi.json) matched; noisy max error 2.22e−16 | Statsmodels execution |
| Regression design matrix | Patsy 1.0.2 formula `y ~ 1 + x + C(group)` → `[[1,0,1],[1,1,2],[1,0,5]]`; expected drop and raise modes | [Archived Patsy result](../bulk-intake/patsy-legacy-matrix/README.md) with exact old dependency bundle | Model fit, general formulas or newer Patsy |
| Seeded derivative-free calibration | CMA-ES seed 23 reaches objective within `1e-5` of exact optimum | [Two archived runs](../bulk-intake/cmaes-seeded-replay/README.md) agree byte-for-byte; independent exact score gap 4.29e−7 | Cross-runtime trace identity, other seeds and hosted execution |
| Minimum-cost assignment | Munkres square cost 9, wide and tall cost 3 with two co-optima each | [Real archived assignment API](../bulk-intake/munkres-legacy-assignment/README.md), independently enumerated minima | Pinned upstream Git source, not the historical wheel; no general tie-order claim |
| Continuous sensitivity | 2,048 evaluations → first and total indices [.2,.8] ±.04 | [Halton substitute](../../examples/continuous-sensitivity/archived-wasi.json), max error .00908 | Original Sobol sample and SALib API |
| Binary mesh | One legacy-shaped compressed triangle + separate multi-block stress fixture | [Archived VTU result](../vtu/binary-wasi-acceptance.json), all geometry, supported scalar arrays and offsets decoded | Original retained file, arbitrary VTU features, meshio API |
| Compressed VTU write | Triangle mesh with point/cell scalars → 1,064-byte VTU | [Archived writer](../vtu/BINARY-WRITE.md) and independent decode confirm geometry, attributes and negative zero | Arbitrary mesh types, native meshio API, hosted artifacts |
| Typed spreadsheet | Preserve LX/42; sample JSON → sum 6 and gradient [2,4,6] | [Typed XLSX](../xlsx/wasi-acceptance-final.json), 3,080 exact bytes; malformed 4,814-byte input refused by structure | General openpyxl writing, arbitrary spreadsheets, native Site export |
| Geographic TIFF | 16 Int16 pixels, EPSG:4326, first center (10.25,19.75) | [Independent GDAL read](../../examples/legacy-geotiff/gdal-verification.json) of the [guest TIFF](../../examples/legacy-geotiff/legacy-raster.tif) | Rasterio/GDAL in guest, generic CRS and TIFF |
| Numeric TIFF | Independent official source ZIPs; uncompressed 4×5 uint16 → all 20 values | [ImageIO/tifffile](../bulk-intake/imageio-tiff/wasi-acceptance.json), constrained archived round-trip | Official wheels, native codecs, generic formats |
| Compressed NetCDF4 read | Old schema, signed i4, 3×4 → values 0–11, sum 66, applied zlib | [Archived NetCDF4 reader](../netcdf4/wasi-acceptance.json) fixed real regenerated HDF5 inputs; independent C reader and raw zlib confirm | Original file, arbitrary HDF5, guest write/API |
| Compressed NetCDF4 write | Two 3×4 signed i4 grids → 8,819-byte files, sums 66 and 132480 | [Archived writer](../../examples/legacy-netcdf/README.md) and independent netCDF-C plus HDF5 decode confirm all values and applied filters | Fixed one-variable schema only; no generic netCDF4 API |
| Symbolic join | `north → 2`, `south → 4`; contradictory input produces no bindings | [Archived seven-package Git-source closure](../bulk-intake/logic-stack/README.md) and missing dependency rejection | No official wheel or complete SymPy stack claim |
| Symbolic algebra | Factor an exact polynomial, definite integral 25/12, and √2 to 80 significant digits | [Archived SymPy acceptance](../bulk-intake/symbolic-acceptance/README.md) with independent exact and high-precision oracles; separately checks real missing-dependency rejection | Coverage is limited to fixed calls; no general API claim |
| Labeled-array analysis | `cohort` and `feature` labeled groups give `[[18,6],[15,18]]`; reorder and selection preserved | [Archived xarray acceptance](../xarray/README.md) and independent full output comparison | Existing import-only mmap shim; actual memory mapping unsupported; selected historical dependency versions differ |
| Table join and aggregation | Left join: 7 ordered rows, 4 nullable groups and retained data types; all-missing total stays null | [Archived pandas case](../pandas-table/README.md), independent SQL and historical-version pandas host comparison | In-memory scoped case; no general pandas, mmap, Parquet or Arrow claim |
| Graph path | NetworkX 3.7: 4-node path length 3, correct path, disconnected case raises `NetworkXNoPath` | [Archived NetworkX acceptance](../bulk-intake/networkx-legacy-path/README.md); wheel comparison 294/295 retained files identical | Existing lazy bz2 patch; codecs and optional backends untested |
| Scientific YAML configuration | Preserve nested values and scalar types, including `"007"`, null and numeric array members; reject unregistered tag | [Archived PyYAML 6.0.4](../bulk-intake/pyyaml-legacy-roundtrip/README.md), safe API and exact upstream source pins | Native libyaml, YAML 1.2, broad parser compatibility |
| Native SciPy linear programming | Fixed legacy LP → `x=(3,0)`, objective 3, zero slack | [Real SciPy HiGHS guest](../native-linprog/fft-acceptance/README.md) plus [three separate solver outcomes](../native-linprog/status-probe/highs-status-result.json), all within original caps | External highspy, all solver modes and Sites |
| Integer linear programming | Fixed 2-variable MILP gives unique integer solution `(1,2)`, objective −10 | [Genuine SciPy MILP subcase](../native-scipy/milp-stats-smoke/README.md) in the 146-register guest | Combined run also tested stats and exited 1 on missing BSpline import; stats and prior-function runtime regression on this pair are not passed |
| Native SciPy FFT | 1-D complex 7-point and real 7/8-point transforms | [Same HiGHS/FFT runtime](../native-linprog/fft-probe/fft-result.json) with independent direct DFT; maximum error 1.78e−15 | Other FFT modes, threads or deployments |
| 3-D nearest neighbors | Distinct seven-point query → exact nearest labels and tie-safe distances | [Real cKDTree restaged spatial ZIP](../native-scipy/ckdtree-new-3d/knn-3d-result.json), exhaustive maximum distance error 5.02e−17 | Arbitrary tie order, interrupted old query result and hosted execution |
| Narrow SciPy interpolation | Real 1.18.1 code and five native modules statically linked | [Static boundary](../scipy-interp/narrow-link/evidence-static.json) retains 55 original registrations; added import is denied by the pinned runner | Candidate still needs metered real API execution; previous interrupted work not replayed |
| Original sklearn KMeans | Old four-point procedure/seed 3 → centers `[[0,0.5],[10,10.5]]`, labels `[0,0,1,1]`, inertia `1` | [Genuine archived scikit-learn 1.9.1](../native-kmeans/reviewed-fit/README.md) and compiled Lloyd kernel; 568,377,476/650M fuel, exit 0, 96 MiB cap | Historical Linux package version 1.6.1, other data sets, general sklearn APIs and Sites |

For the next task provide only **Goal**, **Pass**, and **Handoff**. The
handoff row records exact input identity, expected value or tolerance,
actual measured result, an evidence link, and the boundary. Do not rerun
a completed fixture just to create a new row; test a missing operation,
runtime limit, or native dependency instead.

The [clean-checkout I/O replay](REPRODUCE-IO.md) documents four archived WASI replays and independent verification using pinned preexisting runtimes.

[Exact VTU runtime recovery](../vtu/runtime-recovery/REBUILD.md) matches retained output hashes, but a fresh checkout lacks two pinned seeds.
