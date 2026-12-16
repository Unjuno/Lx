# LX library coverage: original 114 distributions

**Eight of the 19 requested libraries have a recorded computation using the actual library:** NumPy, SciPy, SymPy, pandas, scikit-learn, ASE, scikit-fem and CVXPY. Five of those eight have a hosted v70 computation. Only NumPy among the 19 is directly evidenced on v71 in the [targeted acceptance][71]. This is not a claim about what else might run.

Across all 114 names, the records below support **55 imports**, **53 with a package operation** and **10 with a hosted v70 package operation**. Two further hosted imports were dependency checks only. This is an evidence count across different versions and runtime pairs, not the contents of one install, exact Linux parity, or a completion percentage.

## Read the table

- **Legacy** is the version requested by the [four original locks](https://github.com/Unjuno/Lx/tree/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu). All four Git blob IDs and all 150 lock entries matched the [historical crosswalk][inv]; normalized name, version, filename and wheel SHA-256 give 114 unique pins. The 19 priority names appear first. Of 53 package operations, 44 match the legacy version label; this does not establish identical artifacts. Distribution names follow the locks (PyTorch = `torch`, XGBoost = `xgboost-cpu`, UMAP = `umap-learn`).
- **Packaging** records the LX version in the cited profile. B = [v70 built-in][arc] (a local example may use an earlier archived pair), B* = explicit subset, D = optional mounted v70 dependency, Z = separate archived source or dependency bundle, C = archived compiled package, R = scoped WASI source rebuild (not the legacy wheel), including patched Python sources and statically linked extensions where specified, V56 = package files in the archived v56 ZIP. The packaging label alone never proves import; the L checks are separately supported by the [direct-zone run][direct]. A **slice** is extracted or ported source, not a package installation; **probe** is a staged but unsuccessful test. **pin** and **ABI** mean only a legacy universal or platform-specific wheel pin is credited, respectively, not an LX package. Neither proves incompatibility with every possible port.
- **Import** and **API** mark actual package import and actual package operation, respectively. L = local WASI; 70 or 71 = that owner-only hosted version. The columns show selected positive evidence, not every invocation. **Hosted** repeats the hosted scope explicitly; 70i = dependency import only. A dash means no qualifying evidence in this review, not a failed run. A substitute, native host oracle, model export, or isolated source slice never earns the original package a check.
- These are historical records, not a live probe. Check the [exact runtime pairs][profiles] and [missing runtime assets][offline] before attempting reproduction. In particular, the offline classifier and statistical profiles are **not** additions to the deployed Site.

| Distribution | Legacy | Packaging | Import | API | Hosted | Scope or alternative |
| --- | --- | --- | --- | --- | --- | --- |
| numpy | 2.2.6 | B 2.5.4 | L,70,71 | L,70,71 | 70,71 | [Spectrum][70]; v71 [interpolation canary][np71] calls NumPy `array_equal` and `nextafter` ([hosted receipt][71]). The integer smoke is separate. |
| scipy | 1.15.3 | B* 1.18.1 | L,70 | L,70 | 70 | [K-means/vq][70]. Offline, on separately pinned profiles: [LP/FFT/KD tree][sc], [sem + t][st], [integrals and sums][tsns], [stiff real BDF][bdf], and [complex ZVODE Adams][zvo], and [HiGHS MILP versus LP relaxation][hgmilp]. The ODE rows prove only their fixed inputs; not QuTiP, Sites, or general SciPy parity. |
| sympy | 1.14.0 | B 1.14.0 | L | L | – | [Polynomial factorization, integral 25/12 and 80-digit root][sym]. |
| pandas | 2.2.3 | B 3.1.0 | L | L | – | [Seven-row left join, groups and nullable sums][pd]. |
| torch | 2.7.1+cpu | probe | – | – | – | [PyTorch import][adprobe]: ctypes unavailable. [Autograd matrix][ad] is an alternative. |
| jax | 0.5.3 | probe | – | – | – | [JAX import][adprobe]: missing jaxlib.cpu_feature_guard. [Autograd Hessian][autograd] is separate. |
| scikit-learn | 1.6.1 | B* 1.9.1 | L,70 | L,70 | 70 | [One-hot + held-out tree][70]. Offline only: [KMeans][km], [binary logistic regression][lr]. |
| xgboost-cpu | 3.0.2 | ABI | – | – | – | [Export inference][tree] is separate from [offline native C++ scoring][xgbcpp], which loaded one pinned XGBoost 3.0.2 model and matched five binary32 scores, including a missing-value case. Neither establishes Python package import, a general input API, training, or Sites support. [Residual stumps][boost] are separate. |
| lightgbm | 4.6.0 | ABI | – | – | – | [Native C++ Tree][lgbcpp] checked 9 scores and 18 leaf indices from two pinned trees; no Python import, training, or full C API. [Export inference][tree] is separate. |
| pymc | 5.23.0 | slice 5.23.0 | – | – | – | [NormalProposal and metrop_select][bayes] in an LX loop, not PyTensor or pm.sample. |
| numpyro | 0.18.0 | slice 0.18.0 | – | – | – | [R-hat and HPDI][bayes], not JAX or SVI. [Variational objective][70] is a substitute. |
| cvxpy | 1.6.5 | R 1.6.5 | L | L | – | [One sparse QP][cvxpassed] through the SciPy canonicalizer and OSQP 1.0.4. Four optional imports deferred in the upstream source; not the unmodified wheel or other solvers. [Earlier probes][cvx] stopped at scipy.signal and scipy.stats. |
| qutip | 5.2.0 | slice 5.2.0 | – | – | – | [PreSetWiener and Verner 7 table][qd] only; [closed evolution][70] uses math. |
| ase | 3.25.0 | D 3.25.0 | 70 | 70 | 70 | [Official Cu EMT subset][70]: four atoms, −0.02675507 eV. [Elasticity][components] uses a source slice. |
| pyscf | 2.8.0 | slice 2.8.0 | – | – | – | [Spin–orbit matrix][components] uses cg_spin, not SCF. [H₂ STO-3G][70] uses stdlib. |
| scikit-fem | 11.0.0 | Z, D 11.0.0 | L,70 | L,70 | 70 | [Original P1 solve][70]: 289 DOF, L² error 0.00537749. [Offline upstream source][fem] assembled and solved a 16 DOF problem. The [separate heat example][heat] uses a renamed basis slice. |
| shap | 0.47.2 | slice 0.47.2 | – | – | – | [TreeSHAP functions][tree] under another module name. [Original fixed forest][70] used a separate implementation. |
| umap-learn | 0.5.7 | slice 0.5.7 | – | – | – | [Fuzzy graph][bayes] with supplied neighbours, no layout or JIT. [96-row pipeline][70] is separate. |
| hdbscan | 0.8.40 | slice 0.8.40 | – | – | – | [Unlabelled fit][hdbfit] in lx_dense, not the estimator API. [Validity][bayes] uses supplied labels. |
| affine | 3.0.1 | D 3.0.1 | 70 | 70 | 70 | [Raster pixel centers and inverse][70]. |
| alembic | 1.20.1 | pin | – | – | – | – |
| arviz | 0.21.0 | pin | – | – | – | [Shortest-interval arithmetic][70] only. |
| attrs | 26.1.0 | Z, D 26.1.0 | L,70 | L | 70i | [Nested records][wave]; [Affine imports attrs][70] as a dependency. |
| cachetools | 8.0.5 | Z 8.0.5 | L | L | – | [LRU eviction][six]. |
| certifi | 2026.11.20 | pin | – | – | – | – |
| cffi | 2.1.1 | ABI | – | – | – | – |
| cftime | 1.6.6.1 | ABI | – | – | – | – |
| clarabel | 0.11.1 | ABI | – | – | – | – |
| click | 8.5.1 | Z 8.5.1 | L | L | – | [CLI bounds][six]. |
| click-plugins | 1.1.1.2 | pin | – | – | – | – |
| cligj | 0.7.2 | pin | – | – | – | – |
| cloudpickle | 3.1.3 | Z 3.1.2 | L | L | – | [Serialize a test callable][cp]. |
| colorlog | 6.12.0 | pin | – | – | – | – |
| cons | 0.4.7 | Z 0.4.7 | L | L | – | [List tail][logic] in a seven-source closure. |
| contourpy | 1.4.0 | V56 1.4.0 | L | L | – | [Direct-zone receipt][direct]: Five level-set intersections for a time/depth grid. |
| control | 0.10.2 | probe | – | – | – | [Probe ran out of fuel][probe]. A [step substitute][work] passed. |
| crc32c | 2.9.post0 | ABI | – | – | – | – |
| cycler | 0.12.1 | Z 0.12.1 | L | L | – | [Cartesian product][six]. |
| dask | 2025.5.1 | pin | – | – | – | [Chunked sum][work] only. |
| dill | 0.4.1 | pin | – | – | – | – |
| donfig | 0.8.1.post1 | pin | – | – | – | – |
| duckdb | 1.3.0 | ABI | – | – | – | – |
| etuples | 0.3.10 | Z 0.3.10 | L | L | – | [Expression evaluation][logic] in a seven-source closure. |
| filelock | 4.5.3 | pin | – | – | – | – |
| fonttools | 4.69.1 | V56 4.67.0 | L | L | – | [Direct-zone receipt][direct]: Five plot coordinates and their inverse. |
| fsspec | 2026.9.0 | Z 2026.9.0 | L | L | – | [Memory filesystem][fsspecmem]: write and read one int32 tile, cross-row range and seek. Official source tag only; not a wheel or other backend. |
| gmpy2 | 2.2.1 | ABI | – | – | – | [Dyadic arithmetic][dyad], not MPFR. |
| h5netcdf | 1.8.3 | pin | – | – | – | – |
| h5py | 3.13.0 | ABI | – | – | – | [Pyfive reader][nc], not h5py. |
| highspy | 1.10.0 | ABI | – | – | – | [SciPy HiGHS][sc], not standalone highspy. |
| imageio | 2.38.2 | Z 2.38.2 | L | L | – | [Uncompressed 4×5 uint16 TIFF round-trip][tiff]. |
| jaxlib | 0.5.3 | probe | – | – | – | [Staged source][adprobe] failed to load. [C object only][jaxobj], no XLA pass. |
| jinja2 | 3.1.6 | Z 3.1.6 | L | L | – | [Escaped sensor report][sensor], using the version-pinned source/bytecode bundle; not a full template-engine test. |
| joblib | 1.6.0 | V56 1.6.0 | L | L | – | [Direct-zone receipt][direct]: Fixed 3×4 int32 matrix through trusted in-memory dump/load. |
| kiwisolver | 1.5.1 | V56 1.5.1 | L | L | – | [Direct-zone receipt][direct]: Constrained chart geometry (40, 80, 180). |
| lazy-loader | 0.6 | Z 0.6 | L | L | – | [Lazy stdlib import][six]. |
| llvmlite | 0.44.0 | ABI | – | – | – | – |
| locket | 1.0.0 | pin | – | – | – | – |
| logical-unification | 0.4.7 | Z 0.4.7 | L | L | – | [Repeated variable][logic] in a seven-source closure. |
| mako | 1.4.3 | pin | – | – | – | – |
| markdown-it-py | 4.3.0 | Z 4.3.0 | L | L | – | [CommonMark report parse][mdpyg]: heading, link and fenced code. [Previous rendering][md] used 3.0.0. |
| markupsafe | 3.0.4 | Z 3.0.4 | L | L | – | [Direct escape][sensor] from the donor Python bundle; no native speedup claim. |
| matplotlib | 3.10.3 | B 3.11.2 | L | L | – | [Agg heat map][plot]: 104 × 88 PNG on archived v56. |
| mdurl | 0.1.2 | Z 0.1.2 | L | L | – | [Provenance URI parsing][mdurlprov]: Unicode, escapes, protected query and exact round trips. No URL access or network test. |
| meshio | 5.3.5 | pin | – | – | – | [Restricted VTU][work] uses a separate implementation. |
| minikanren | 1.0.5 | Z 1.0.5 | L | L | – | [Finite join][logic] in a seven-source closure. |
| ml-dtypes | 0.7.0 | ABI | – | – | – | – |
| mpmath | 1.3.0 | B 1.3.0 | L,70 | L,70 | 70 | [80-digit root][past]. [Welch][70] uses [betainc][lx]; interpolation does not. |
| multipledispatch | 1.0.0 | D 1.0.0 | L,70 | L,70 | 70 | [Typed dispatch][70], [separate source build][sl]. |
| multiprocess | 0.70.19 | pin | – | – | – | – |
| netcdf4 | 1.7.2 | ABI | – | – | – | [Pyfive reader][nc] and [scoped writer][work], not netCDF4. |
| networkx | 3.7 | B 3.7 | L | L | – | [Four-node shortest path and disconnected case][nx]. |
| numba | 0.61.2 | ABI | – | – | – | – |
| numcodecs | 0.17.1 | ABI | – | – | – | – |
| opt-einsum | 3.4.0 | B 3.4.0 | 70 | 70 | 70 | [Integer contraction, all 80 values][70]. |
| optuna | 4.3.0 | pin | – | – | – | [Four-trial grid][70] only. |
| osqp | 1.0.4 | R 1.0.4 | L | L | – | [Public Python API][osqppy] solved a three-variable sparse QP in metered WASI. No CVXPY, optional backend, codegen or hosted result. |
| packaging | 26.4 | Z, D 26.4 | L,70 | L | 70i | [Requirement markers][wave]; [Patsy imports packaging][70]. |
| partd | 1.4.2 | pin | – | – | – | – |
| patsy | 1.0.3 | D 1.0.3 | 70 | 70 | 70 | [3×2 design matrix][70]; separate [1.0.2 case][pa]. |
| pillow | 13.0.0 | B 13.0.0 | L | L | – | [Decode and compare all pixels][plot] against Agg on archived v56. |
| polars | 1.30.0 | ABI | – | – | – | – |
| pyamg | 5.3.0 | ABI | – | – | – | [64×64 Poisson][work] via a different solver. |
| pyarrow | 20.0.0 | ABI | – | – | – | – |
| pycparser | 3.12 | Z 2.23 | L | L | – | [C function syntax tree][pc]. |
| pygments | 2.21.0 | Z 2.21.0 | L | L | – | [SQL lexing][mdpyg]: exact 12 token records and lossless source, not SQL evaluation or validation. |
| pynndescent | 0.8.0 | pin | – | – | – | – |
| pyparsing | 3.3.3 | Z 3.3.3 | L | L | – | [Bounded arithmetic parsing][wave], projected dependency. |
| pyproj | 3.7.1 | ABI | – | – | – | [Web Mercator arithmetic][70], not PROJ. |
| pytensor | 2.31.7 | ABI | – | – | – | – |
| python-dateutil | 4.0.0 | V56 2.9.0.post0 | L | L | – | [Direct-zone receipt][direct]: Repeated-hour ISO offsets to elapsed seconds. |
| python-flint | 0.7.1 | ABI | – | – | – | [Dyadic enclosure][dyad], not Arb. |
| pytz | 2026.6 | V56 2026.6 | L | L | – | [Direct-zone receipt][direct]: Four UTC observations through a daylight transition from a single pinned TZif file. |
| pywavelets | 1.8.0 | ABI | – | – | – | – |
| pyyaml | 6.0.4 | Z 6.0.4 | L | L | – | [Safe configuration round trip][yaml]; no native libyaml. |
| rasterio | 1.4.3 | ABI | – | – | – | [Scoped GeoTIFF][work], not Rasterio. |
| rich | 15.0.0 | Z 15.0.0 | L | L | – | [Exact plain-text sensor report][richsensor] with signed means and Unicode labels. Other Rich APIs and Sites unverified; transitive metadata is not an API check. |
| salib | 1.5.1 | pin | – | – | – | [Preparation rejected][inv]; [Halton sensitivity][work] is a substitute. |
| scikit-image | 0.25.2 | ABI | – | – | – | – |
| scs | 3.3.2 | R 3.3.2 | L | L | – | [One CVXPY second-order cone solve][scsrun] via upstream sparse-direct AMD/QDLDL; [WASI rebuild][scsabi] disables POSIX signal handling and corrects three callback signatures. No unmodified wheel, other modes or Sites result. |
| setuptools | 84.2.1 | pin | – | – | – | – |
| shapely | 2.1.1 | ABI | – | – | – | [Rectangle overlap][70], not GEOS. |
| slicer | 0.0.8 | Z 0.0.8 | L | L | – | [Alias-based slicing][sl] and [a separate upstream alias row][slicerrun]. The SHAP prefix reached an omitted `shap.utils`; no SHAP API pass. |
| sqlalchemy | 2.1.10 | ABI | – | – | – | – |
| statsmodels | 0.14.5 | ABI | – | – | – | [OLS][work] without Statsmodels. |
| threadpoolctl | 3.8.0 | V56 3.7.0 | L | – | – | [Direct-zone receipt][direct]: Class import only; no controller or pool scan. |
| tifffile | 2026.12.12 | Z 2026.12.12 | L | L | – | [Uncompressed 4×5 uint16 TIFF round-trip][tiff]. |
| toolz | 1.2.0 | Z 1.2.0 | L | L | – | [Streaming partitions and totals][wave]. |
| tqdm | 4.70.1 | Z 4.70.1 | L | L | – | [Disabled monitor and display; default warned][six]. |
| typing-extensions | 4.16.0 | Z 4.16.0 | L | L | – | [Type alias][six]. |
| tzdata | 2026.6 | V56 2026.6 | L | – | – | [Direct-zone receipt][direct]: ZoneInfo read NY transitions from a bundled TZif resource, not a tzdata computation. |
| xarray | 2026.9.0 | C 2026.9.0 | L | L | – | [Labeled groupby and selection][xa] with a restricted mmap shim. |
| xarray-einstats | 0.11.0 | Z 0.11.0 | L | L | – | [Batched labeled calibration matmul][xemat]: exact coordinates, eight values and three rejects. Upstream source with archived xarray projection; not its wheel, other APIs or Sites. |
| zarr | 3.0.8 | pin | – | – | – | – |

## Independent checks

The [baseline](https://github.com/Unjuno/Lx/tree/ab0d7f263c59285465bec51ac31cbc16ce1d3167) and the new local records were checked without dispatching another guest or contacting Sites.

- **Hosted evidence.** All 38 [v70 catalog][70] source digests matched: 36 source files and two literal cases recovered from the pinned generator. The ASE and scikit-fem reference bytes match reported hosted digests. The H₂ reference bytes are local only. The v71 integer smoke alone is not a NumPy test; the separate [interpolation fixture](../../examples/wasi_interpolation_boundaries.py) calls NumPy directly.
- **Offline estimators.** The [small logistic][dense], [sensor logistic][lr] and [KMeans][km] source and stdout digests matched. All three use the same WASM/ZIP pair `909985ce…/21d21bed…`. A separate seven-parameter Newton fit on the 192-row sensor set matched 64/64 held-out predicted labels; maximum probability delta 1.49e−7. Actual label accuracy was **33/64**, tied with the constant classifier. Rational Lloyd updates reproduced 12 training and 12 test assignments with SSE 185/16.
- **Offline interval.** For [Student-t][st] on [0,1,3,4], df = 3, the interval endpoints differ from 2 ± √10 by at most 2.67e−15 using the saved decimal values. Only the indicated SciPy objects were exercised.
- **New layered conduction.** [Pinned thermal receipt][heat], stdout SHA-256 `d2154160…`. Series resistance gives 16 W and the seven column temperatures 10, 12, 18, 26, 27, 29, 30 °C. A separate dual-strip flux balance on all 35 nodal values gave maximum error 3.59e−13 K, maximum interior residual 6.05e−12 W or less, boundary rates +16 and −16 W, and Dirichlet integral 320 W·K. The reference basis was extracted under a different namespace.
- **New tree inference.** [Four exported models][tree], stdout SHA-256 `1686a710…`. Independent leaf-path weighting and exhaustive feature permutations checked 26 scores and 70 contributions including bias. Maximum absolute differences versus the guest: 1.20e−7 for scores, 4.45e−16 for contributions. Versus native references: 1.20e−7 and 2.18e−7, respectively. This tests export inference and the extracted algorithm, not a full SHAP installation or LX training on either booster.
- **Bayesian and exploratory kernels.** [Saved results][bayes], stdout SHA-256 `984f59c1…`. Two chains of 20 retained samples give R-hat 1.158418 and split R-hat 1.153277. The minimum-width 80% interval by the saved index convention is [−0.41618, 0.55116]. This is not evidence of convergence. Cluster scores weighted by their sizes reproduce both totals, with noise included in the denominator. Independent fuzzy unions matched all 36 graph entries within 5.97e−8.
- **Unlabelled dense fit.** [Two HDBSCAN port fixtures][hdbfit], receipt `559795c4…`. Both regenerated input digests, three groups of 32, and the noise masks (0 or 3 outliers) match. An independent all-pairs minimax path calculation matched all six persistence values to 4.45e−16 and both membership sums to 1.43e−14 using compensated summation. All 96 saved individual memberships agree within rounding; the 99-row case saves only their sum. This check applies to the separated, unsplit fixture groups.
- **Screened Poisson.** [Official scikit-fem source][fem], tag 11.0.0, not a wheel (distribution metadata reports `unknown`). All 136 Git blobs match the recorded manifest. A second independent 4 × 4 Gauss rule on each Duffy-mapped triangle matched the 256 rounded matrix entries to 3.49e−13, 16 loads to 4.27e−14 and 16 solution values to 6.67e−16. The free residual with the independently assembled matrix was at most 1.43e−14.
- **Graphics.** [Archived v56 heat diffusion][plot] used Matplotlib and Pillow directly. Independent weighted walks and standard-library PNG decoding matched every RGBA value of the 9,152 pixels, with total heat 3 and peak 1,358/4,096. This was not a hosted graphics test.
- **Time and depth.** [The first v56 run][td] reached its fuel cap with empty output. [A distinct direct-zone probe][direct] printed individual start and result lines. Six package operations, the tzdata resource read, and the threadpoolctl import met independent references with 253,903,537 guest ticks. The earlier attempt was not replayed; host-only checks are excluded.
- **Spin and elasticity.** [Separate upstream components][components] in one local guest. Independent fixed-M blocks and the polynomial H² + H/2 − 3I/2 gave a maximum absolute error of 2.23e−16 or less. All 81 stiffness entries, six stress components, energy 155/8,192 and 18 stress calls agreed exactly. Neither slice is a new package import.
- **Damped qubit.** [Offline receipt][qd] SHA-256 `3626e81a…`, stdout `909c0f4e…`. Analytic amplitude damping and cumulative phase shifts match four states to 1.24e−13 in complex entries and 1.01e−13 in purity; final purity 29/32. The solver is separate from QuTiP.
- **Python OSQP.** [One metered WASI receipt][osqpr] from the upstream 1.0.4 interface with its built-in binding. Solution (0, 7/5, 13/5), objective 26/5, 75 iterations; independent rational stationarity error under 1.12e−12. This is the same version label as the legacy Linux wheel, not that wheel. The [separate OSQP C 1.0.0 run][osqpc] does not count as a Python package operation.
- **Import boundaries.** The [torch/JAX probe][adprobe] exited normally because it caught the errors; both imports were blocked. [Autograd 1.9.1][autograd], outside the original 114, returned loss 149/16, gradient (67/4, −13/4) and Hessian ((57/2, −3), (−3, 29/2)), independently verified by analytic differentiation. [Both CVXPY probes][cvx] (`d8695dba…`, `e4a5f522…`; same prefixed code `e85d02b1…`) exited 1 before solving. These are bounds for particular staged source trees and runtime pairs, not universal impossibility claims.

[70]: ../../examples/catalog-v70-38.json
[71]: ../../production-acceptance-v71.md
[inv]: ../../../../docs/lx-compatibility.json
[arc]: ../../../../docs/LIBRARIES.md
[lx]: ../../../../dispatch/lxscience/__init__.py
[work]: WORKFLOW-HANDOFF.md
[profiles]: EXACT-RUNTIME-MATRIX.md
[offline]: GITHUB-ONLY-REPRODUCIBILITY.md
[sc]: ../native-scipy/combined-native/combined-result.json
[st]: native-stats/student-scoped/student.terminal.json
[sym]: ../bulk-intake/symbolic-acceptance/README.md
[pd]: ../pandas-table/README.md
[ad]: ../../examples/autograd-matrix-backward/MATRIX-AUTOGRAD-OFFLINE.md
[km]: native-logistic/kmeans-regression/kmeans-140-regression-terminal.json
[lr]: native-logistic/sensor-drift-fixture/sensor-drift-terminal.json
[dense]: native-logistic/dense-binary-acceptance/logistic-140-real-terminal.json
[boost]: ../../examples/legacy-boosted-regression/README.md
[wave]: ../wave2/README.md
[pa]: ../bulk-intake/patsy-legacy-matrix/README.md
[sl]: ../bulk-intake/symbolic-source-batch/README.md
[past]: ../../../../recovery/library-compat/verification-outputs-extra-regression.jsonl
[nx]: ../bulk-intake/networkx-legacy-path/README.md
[six]: ../bulk-intake/source-batch/WASI-EVIDENCE.md
[logic]: ../bulk-intake/logic-stack/README.md
[tiff]: ../bulk-intake/imageio-tiff/README.md
[yaml]: ../bulk-intake/pyyaml-legacy-roundtrip/README.md
[xa]: ../xarray/README.md
[cp]: ../../../../recovery/library-compat/verification-outputs-directory-regression.jsonl#L10
[pc]: ../../../../recovery/library-compat/verification-more-libraries.jsonl#L26
[md]: ../../../../recovery/library-compat/verification-outputs-extra-regression.jsonl#L8
[probe]: ../../examples/thermal-zoh/offline-probe-evidence.json
[dyad]: ../../examples/legacy-exact-arithmetic/README.md
[nc]: ../netcdf4/README.md
[heat]: thermal-p1/
[tree]: native-tree-ml/
[bayes]: bayes-exploratory-kernels/
[adprobe]: autodiff-source-boundary/receipt.json
[hdbfit]: hdbscan-dense-fit/
[autograd]: autograd-nonlinear/receipt.json
[cvx]: cvxpy-osqp/
[qd]: qt-damped-components/damped-terminal.json
[plot]: plot-heatmap/
[components]: pyscf-ase-components/
[jaxobj]: jaxlib-native-prefix/
[treeabi]: tree-abi-probe/
[td]: time-depth-boundary/
[osqpc]: cvxpy-osqp/solver-result.json
[fem]: skfem-public-screened/
[osqppy]: cvxpy-osqp/METERED-OSQP.md
[osqpr]: cvxpy-osqp/lx-result.json
[direct]: time-depth-direct/
[cvxpassed]: cvxpy-osqp/cvxpy-canon-result.json
[lgbcpp]: native-lightgbm-tree/terminal.json
[sensor]: sensor-report/lx-result.json
[slicerrun]: shap-slicer-prefix/terminal.json
[fsspecmem]: fsspec-memory/terminal.json
[scsrun]: cvxpy-scs-abi/corrected/lx-result.json
[scsabi]: cvxpy-scs-abi/corrected/README.md
[xemat]: xarray-einstats-matmul/terminal.json
[richsensor]: rich-sensor/terminal.json
[mdpyg]: markdown-pygments-report/terminal.json
[mdurlprov]: mdurl-provenance/terminal.json
[np71]: ../../examples/wasi_interpolation_boundaries.py
[xgbcpp]: LX-NATIVE-MODEL-SCORING.md
[tsns]: scipy-tanhsinh-nsum/guest-terminal.json
[bdf]: scipy-ode-bdf/guest-receipt.json
[zvo]: scipy-zvode-adams/guest-receipt.json
[hgmilp]: scipy-highs-milp/guest-receipt.json
