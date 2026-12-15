# LX WASI: tested scientific workloads, first port batch

Live evidence, 2026-12-15 JST. The authorized owner-only Site ran these workloads on v70, build `7ee6bae93b78e5ec4d94c942667564f0a4999235dc835d7adcc55ca6de77be84`. The Worker, store binding, visibility and built-in package inventory did not change. This is a tested set of workloads, not a claim of full Linux library/API parity.

| Source / operation | Result observed on Sites | Guest time; fuel |
| --- | --- | --- |
| [NumPy spectrum](wasi_spectrum.py) | Peaks at 7 Hz and 19 Hz; amplitudes 2 and .75 | 1.503 s; 205,154,468 |
| [Piecewise linear interpolation](wasi_interpolation_boundaries.py) | Fixed values, knots, endpoints and both sides of range checked | 2.293 s; 132,246,322 |
| [Normal-mean inference](wasi_normal_mean.py) | Prior and data from the old PyMC fixture; same joint log density, posterior mean .2, variance 1/3, two-sided z-test p=.671373240541 | 2.078 s; 69,960,060 |
| [Bounded 2-variable LP/QP](wasi_constrained_2d.py) | Verified fixed LP/QP examples, 3 old fixture optima (with documented bounded adaptation), infeasible and exact-degeneracy checks | 0.719 s; 46,106,020 |
| [Binary logistic regression](wasi_logistic.py) | Fits a new small model; held-out probabilities [.9,.5,.1,.5] and loss .425009 | 0.605 s; 103,094,338 |
| [Unequal-variance Welch test](wasi_welch.py) | Two-sided p=.037432832625; fractional degrees of freedom; invariance and invalid-input checks | 2.076 s; 145,501,494 |
| [Two-sensor coherence](wasi_coherence.py) | Coherence 1 at common 8 Hz and 0 for the phase-alternating 24 Hz component | 2.148 s; 132,774,499 |
| [2D finite-element Poisson solve](wasi_fem_2d.py) | Same mesh and quadrature as the old Linux fixture: 289 DOFs, L² error .00537749, old result bytes identical | .624 s; 373,548,449 |
| [Autograd gradients](wasi_autograd_pair.py) | Same two-element quadratic from the old JAX fixture: gradient [2,4]; additionally a coupled quadratic and direction derivative checked in float64 | .627 s; 128,839,559 |
| Fixed multipledispatch 1.0.0 | Same official wheel as the old Linux bundle; integer and string dispatch via exact ZIP `c9bc6311e306b689147e811529d8d2df550df5ebd4acd515e07ee2c680eb9d63` | 1.050 s; 94,155,529 |
| [Fixed Random Forest explanation](forest/README.md) | Named 33,408-byte model input; 16 predictions and 48 Shapley values, checked independently | 2.081 s; 50,343,741 |
| [emcee 3.1.6 normal-model MCMC](wasi_emcee_normal.py) | Exact recorded ZIP; seed 113; 128 × 12 × 1 draws, 1,152 retained; mean .26253111, variance .36459894 | 2.195 s; 192,100,024 |
| [Original scikit-fem 11.0.0 API](wasi_skfem_11_poisson.py) | Exact old wheel source in a read-only directory; 289 DOFs and L² .00537749, 34 bytes match the old result | 2.658 s; 461,334,416 |
| [Bounded HDBSCAN fixture](wasi_hdbscan_small.py) | Old 96×2 Euclidean input; 3 clusters, no noise, all labels and strengths match independent reference. This is a small reimplementation, not the library. | .616 s; 114,336,889 |
| [UMAP fuzzy graph stage](wasi_umap_fuzzy_graph.py) | Fixed 96×6 input, 1,180 directed entries, canonical graph digest independently matched. Graph only; not an embedding. | 2.105 s; 116,151,338 |
| [Bounded UMAP → HDBSCAN](wasi_umap_hdbscan_fixture.py) | Same legacy synthetic input; 80 epochs, output 96×2, trustworthiness .9426373, 3 clusters, ARI 1, noise 0. Legacy trustworthiness was .9500710, so neither bit parity nor library/API equivalence is claimed. | .671 s; 416,583,748 |
| [Fixed normal variational objective](wasi_normal_vi.py) | Same Gaussian objective from the old NumPyro fixture; analytic and searched optimum agree: mean .25, variance .5, ELBO −1.328012123485. Not a NumPyro/JAX runtime. | .619 s; 393,071,049 |
| [Two-stage calibration](calibration/README.md) | Fit 12 points and preserve 2 named files. A new job without the original measurements reused their exact bytes to compute 3 prediction intervals and flag 1 outside; 808-byte validation matched the independent oracle. | 2 jobs; 46,249,999 + 46,263,918 |
| [Fixed ArviZ HDI workload](wasi_hdi_shortest.py) | Old ArviZ 0.21.0 shortest-interval fixture returns [0,8] for [0,…,9]; tie and irregular/singleton cases checked. Not ArviZ package parity. | 2.657 s; 41,348,795 |
| [H₂ STO-3G RHF](wasi_rhf_h2.py) | Old 0.74 Å neutral H₂ fixture, actual Gaussian integrals and 47 SCF updates; energy −1.1167593073964 Hartree. No PySCF API claim. | 1.487 s; 43,240,784 |
| [Fixed random-walk Metropolis](wasi_emcee_metropolis.py) | Exact emcee 3.1.6 ZIP; 20 warmup + 20 retained, 24 accepts/16 rejects; recomputed SHA-256 of all 160 retained bytes. Kernel reproduction, not PyMC compatibility. | 2.743 s; 186,137,210 |
| [Web Mercator and rectangle intersection](wasi_webmerc_rectangle.py) | Legacy EPSG:4326→EPSG:3857 [111319.49079327357, 0] m and exact overlap 1; independent control at 49°N. Not generic CRS/GEOS/PROJ compatibility. | 2.889 s; 41,366,533 |
| [Official ASE 3.25.0 Cu EMT](wasi_ase_cu_emt.py) | Old `bulk('Cu','fcc',a=3.6,cubic=True)` + EMT; four Cu atoms, E −0.02675507 eV, force zero at reported precision, MIC 2.54558441 Å, volume 46.656 Å³. | .726 s; 567,818,797 |
| [Closed two-level state evolution](wasi_qubit_fixed.py) | Old constant H=σx/2 with initial state ∣0⟩ reproduces σz expectation [1,−1]; midpoint amplitudes and norm checked. Not the QuTiP solver API. | 1.451 s; 41,419,086 |
| [Two-factor full factorial design](wasi_doe_fullfact_fixed.py) | All six ordered rows match the prior pyDOE3 `[2,3]` fixture, 96 canonical bytes. | .727 s; 41,870,578 |
| [Classic Latin hypercube](wasi_doe_lhs_fixed.py) | Old pyDOE3 seed 4 fixture: all 24 coordinates and eight strata per column match, 192 canonical bytes. This does not import pyDOE3. | 2.172 s; 112,301,491 |
| [Gaussian filter and numeric derivative](wasi_gaussian_fixed.py) | Fixed sigma=1 reflection and x² derivative at 2=4; five constant samples plus a boundary impulse checked. Uses NumPy, not the ndimage or numdifftools APIs. | 2.147 s; 102,659,255 |
| [Patsy design matrix](wasi_patsy_fixed.py) | Official Patsy 1.0.2 pure-Python wheel bundle; `dmatrix('1+x', …)` returns columns `Intercept`, `x` and all six entries of the old 3×2 matrix. | 1.023 s; 340,140,069 |
| [Four-point K-means](wasi_kmeans_fixed.py) | Actual bundled SciPy `cluster.vq.kmeans2` and `vq` reproduce the old scikit-learn fixture: centers [[0,.5],[10,10.5]], labels [0,0,1,1], inertia 1. Not scikit-learn KMeans API. | 1.828 s; 373,693,190 |
| [Four-trial finite grid](wasi_optuna_grid_fixed.py) | Using NumPy seed 4, scores each candidate exactly once in old order [0,1,3,2]. Same best x=2, loss 0; no Optuna API claim. | .629 s; 111,860,911 |
| [One-hot encoding and held-out decision tree](../../../recovery/v59/canary.py) | Exact historical v59 source on the bundled scikit-learn subset: 3/4 correct, accuracy .75, F1 .8, confusion [[1,0],[1,2]]; verifies unknown categories and a disjoint split. Identical 147 B stdout, not general API compatibility. | 1.556 s; 558,345,119 |
| [Patsy exact old version](wasi_patsy_103_matrix.py) | Official Patsy 1.0.3 plus packaging 26.4 from the old engineering lock. Both load from verified read-only resources; 3×2 design matrix is identical to 1.0.2 at all 70 output bytes. | 1.427 s; 342,892,910 |
| Fixed Munkres 1.1.4 assignment | Same historical input and exact bundle `f7353079fc65cf6b2a05307da94657bbf2bb90488fcceeb0e4e66a2523bbf696`; minimum cost 9 | 2.735 s; 81,341,733 |

Every row reached terminal success without a truncated stdout. The corresponding receipts were read by their original IDs, with the recorded attempt preserved. Times measure guest work, not queueing or network. Tests use synthetic data.

For an agent, the [28-workflow catalog](CATALOG-28.md) is an immutable earlier snapshot; see also the [24-workflow](CATALOG-24.md) and [19-workflow](CATALOG.md) editions. The later additions above are documented in this matrix.

## Run on an authorized Site

Confirm the live runtime and caps using `runner_capabilities`. The interpolation, Welch and coherence fixtures use a registered pure-Python bundle rather than a built-in `scipy.interpolate`, `scipy.stats` or `scipy.signal.coherence` API. From the repository root, regenerate the [lxscience bundle](../../../dispatch/build_lxscience.py) with:

```sh
python3 -I -S -B dispatch/build_lxscience.py /path/to/unused/lxscience.zip
```

Expected SHA-256: `6bbc83e03fa9e85ba889162a5255a5742553e31e9cac9c8ef7c793976a9660f9` (2,381 bytes). If not already present on your authorized Site, register the exact ZIP using `runner_dataset_put` with its expected SHA-256. Pass the returned ID in `inputs.dependency_ids` to the applicable fixture. Registration on one Site does not grant access or register objects on another Site.

For the exact Patsy 1.0.3 example use the [old engineering lock](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/engineering-lock.json) and the same `resources` resolver with NumPy 2.5.4 as the existing base. Keep the two resulting ZIPs separate and register them using segmented transfer: Patsy 230,520 bytes `b9e8efdd04c8f4bd9e8a9dcfb72a2f6ebfce70632618d56d478f137e56f3f19b`; packaging 137,668 bytes `733325b4e7b2a30dea92861d448ec4fb58ab497b7dd018ae8d61a1fd7a3fc48e`. Submit both verified IDs. The fixed canonical output SHA-256 is `a0c2728662a566fee4b3105e53cc8a68a3b5bb0934a36342a6290b53bb7d8653`.

For the Patsy 1.0.2 example regenerate the `resources` ZIP for `patsy` 1.0.2 using [the wheel resolver](../../../dispatch/resolve_wheels.py) and [locked wheel](../../../recovery/library-compat/wheel-lock.json). Use NumPy 2.5.4 as the existing baseline. The ZIP is 230,504 bytes, SHA-256 `7dee73872d12c3999a6398d6e15b494722d8523162c58f9c04f969b81505e484`. Single-call upload was rejected by the transport body limit in this run. Register using the normal segmented transfer in four chunks, then pass the verified SHA-256 in `inputs.dependency_ids`. This test verifies the exact formula and not all Patsy API paths.

For Munkres and multipledispatch use the [existing pinned wheel resolver and canary](../../../recovery/library-compat/prepare_extra_canaries.py) and check the relevant reconstructed ZIP hash above before registration. The name or version alone is insufficient to claim parity. Apart from the explicit dependency bundles above, [forest explanation](forest/README.md) needs its exact named model input, and [two-stage calibration](calibration/README.md) needs its fixed input files plus the first job’s actual saved outputs. The other single-job fixtures need just the advertised built-ins. Consult each row’s source and evidence before submitting.

Submit a reviewed fixture exactly once using `runner_submit_site_wasi`; retain the request ID; recover using `runner_request_receipt` and `runner_result` without resubmission. A failed or missing receipt is not authorization to replay. See [agent instructions](../../../AGENTS.md).

## Exact additional dependencies

- **emcee**: [recorded research-pack ZIP](../../../recovery/research-pack-20261212/emcee-3.1.6.zip), 43,190 bytes, SHA-256 `319b8b3b75f1500e6fe32fa145472f66889d87abbec468ccb6d71a44d588b744`. This is the same bundle used in v68 and was already present on the tested v70 Site. Register it with module verification if your authorized Site doesn't already store it, then pass its ID in `inputs.dependency_ids`. This fixed chain checks a known analytical posterior; it does not prove convergence of other chains.
- **scikit-fem**: Use the exact [official 11.0.0 wheel](https://pypi.org/project/scikit-fem/11.0.0/) at SHA-256 `cc9f2f2ab0f608f228a72f1eb53e0efb93c900991aad0ca355d9355b5034fe5f`. With [the offline directory builder](../../../dispatch/prepare_directory.py), use `--require scikit-fem==11.0.0`, `--wheel` with that hash and wheel file, `--base` with `{"numpy":"2.5.4","scipy":"1.18.1"}`, and an unused `--output` path. Expected directory SHA-256 `e8ec14e6a05b0831308b20525ef344a640f0e10fcf66a39f6b8766d7a9006a00`, 622,809 bytes, 141 files. On an authorized Site, register through its normal segmented transfer, verify completion and whole digest, then pass `inputs.directory_dependency_id`. The v70 prerequisite `scipy.sparse.csgraph.reverse_cuthill_mckee` also passed. This verifies the exact Poisson API fixture, not all scikit-fem methods.
- **ASE**: obtain the exact [official 3.25.0 wheel](https://pypi.org/project/ase/3.25.0/) with SHA-256 `f9a5295e1154da355af04726d001fa76a311c076616d98e49cd9f34fc3afe188`. Build the fixture-only closure using `PYTHONPATH=dispatch python3 -B sites/l1/examples/build_ase_cu_closure.py /path/to/ase.whl sites/l1/examples/ase-cu-closure.json /path/to/new/ase-cu.lxdir`. Expected 1,008,949 bytes/76 files, SHA-256 `075c7081831df5d277256baaf96b4238c9b95c5aa845d38b5ca53a908d35b216`. Preserve the exact upstream sources and license files. Register via normal segmented transfer, then pass the verified ID as `inputs.directory_dependency_id`. For this fixed fixture the code verifies the official package file hash, uses a guest-only HOME with a known absent configuration path, and points EMT at the existing `/work` directory; do not grant a host mount or writable directory. The whole wheel does not fit the current limits, and this is not full ASE API parity.
- [Old Linux crosswalk](../../../docs/lx-compatibility.md): separates currently evidenced operations, migration candidates and packages that need rebuilding or alternatives. An alternative calculation is not automatically an API port.

## What this batch does not establish

The closed-form statistical example is not a PyMC, ArviZ or NumPyro port. The constrained solver handles a bounded LP and a strictly positive diagonal convex QP in two variables, not general CVXPY/HiGHS/OSQP compatibility. The small logistic fit is not scikit-learn/PyTorch/JAX framework compatibility. The fixed H₂ solver does not load PySCF. Former Linux-only native dependencies and the actual PySCF, SHAP, UMAP and HDBSCAN packages remain outside the evidence. The bounded coordinate and cluster examples above are not package compatibility. Older local acceptance of 62 distributions is an independent [operation catalog](../../../recovery/library-compat/LIBRARY-CATALOG.md), not this hosted matrix.
