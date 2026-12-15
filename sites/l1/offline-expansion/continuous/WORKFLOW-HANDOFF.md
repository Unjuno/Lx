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
| Chunked sum | 100,000 integers in 13 chunks → 4,999,950,000, reject missing/duplicate | [Exact recovered output](../../examples/legacy-chunk-sum/archived-wasi.json) | Dask API or cross-job restart |
| Regression | Six linear points → [1,2], R² 1; one independent noisy case | [OLS](../../examples/legacy-ols/archived-wasi.json) matched; noisy max error 2.22e−16 | Statsmodels execution |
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
| Graph path | NetworkX 3.7: 4-node path length 3, correct path, disconnected case raises `NetworkXNoPath` | [Archived NetworkX acceptance](../bulk-intake/networkx-legacy-path/README.md); wheel comparison 294/295 retained files identical | Existing lazy bz2 patch; codecs and optional backends untested |
| Native SciPy linear programming | Host HiGHS result `x=(3,0)`, objective 3, zero slack | [Metered relink evidence](../native-linprog/relink/README.md): native HiGHS modules loaded; archived guest stopped before solve at `scipy.fft` import | FFT dependency, actual LP result and hosted readiness not verified |
| Original sklearn KMeans | 4 old points, state=3 → two fixed centers and true package | [Exact-stage native registry](../native-kmeans/l1-kmeans-builtin-evidence.json) shows all four modules absent; the old host and separate larger reference are not LX passes | Native build and 96 MiB/650M actual run |

For the next task provide only **Goal**, **Pass**, and **Handoff**. The
handoff row records exact input identity, expected value or tolerance,
actual measured result, an evidence link, and the boundary. Do not rerun
a completed fixture just to create a new row; test a missing operation,
runtime limit, or native dependency instead.

The [clean-checkout I/O replay](REPRODUCE-IO.md) documents four archived WASI replays and independent verification using pinned preexisting runtimes.
