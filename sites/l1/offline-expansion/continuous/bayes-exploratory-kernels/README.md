# LX: Bayesian and exploratory kernels in one local WASI guest

**ローカルWASIで検証したのは、ベイズ推定の提案・採否、事後診断、クラスタの評価、近傍グラフの構築です。** 4ライブラリの完全な移植・パッケージ導入や、Sites本番での実行を示すものではありません。短い試験チェーンは収束の証拠になりません。

A single archived [pair A](../EXACT-RUNTIME-MATRIX.md) guest ran [fixed.py](fixed.py)
with a 66,415-byte, read-only project mount. [Terminal](terminal.json):
exit 0, no trap, empty stderr, 307,270,409/650,000,000 fuel, 2.626 seconds
including local module compilation; 1,650 stdout bytes. The runner's
`site_worker` string describes its ABI, **not** a hosted execution.
Neither hosted CI nor deployment was used. This is not an upstream wheel
install. All imports of extracted source are under `lx_kernels`; none
overrides an installed project name.

| Scope (exact versions) | Measured result | Not tested / not implemented |
| --- | --- | --- |
| [PyMC 5.23.0](https://github.com/pymc-devs/pymc/tree/360cb6edde9ccba306c0e046d9576c936fa4e571): original `NormalProposal` and `metrop_select` | Two seeds; 20 warm-up + 20 retained per chain, 14 and 15 accepted after warm-up. Fixed unit Gaussian model with observations 0.2, 0.4: log density at zero −2.856815599614018. | LX provides the loop and analytic log density, not PyTensor, `pm.Model`, `compile_logp`, `pm.sample` or ArviZ. |
| [NumPyro 0.18.0](https://github.com/pyro-ppl/numpyro/tree/fc3a7b169357b516608cb30f51dc2ad53f7c1343): original `gelman_rubin`, `split_gelman_rubin`, `hpdi` | R-hat 1.15842; split 1.15328; 80% empirical interval [−0.41618, 0.55116]. These chains are too short for inference. | No JAX, SVI, ELBO or NumPyro sampler. |
| [hdbscan 0.8.40](https://github.com/scikit-learn-contrib/hdbscan/tree/f0285287a62084e3a796f3a34901181972966b72): `validity_index`, precomputed only | Three supplied groups of four and one noise point. DBCV 0.7489975193; raw-distance variant 0.8036437247. | Validation of labels, **not** fitting. Dense linkage loop ported from Cython by stripping typed declarations and two float casts; no compiled extension. |
| [umap-learn 0.5.7](https://github.com/lmcinnes/umap/tree/9fc083b71eb9c6879bf36aee9409bfa7d6881fe1): `fuzzy_simplicial_set`, `smooth_knn_dist`, `compute_membership_strengths` | Six points, four neighbours including self, explicit kNN input. Maximum absolute graph error 5.53×10⁻⁶. | No Numba/JIT, neighbour search, layout optimisation or `UMAP.fit_transform`. |

## Verify the saved calculation first

Run from this directory: `python3 -IB oracle.py` (standard library; no guest,
network, NumPy or upstream checkout). It compares 103 numeric fields, **not**
just the receipt digest. The oracle uses a completed-square Gaussian posterior
and a fixed tape of independent variates, ordinary sample variance and sorted
intervals, exact rational costs over all 16 spanning trees of each four-point
group, and a separate scalar root solve in exp(−1/σ) for graph weights.
Acceptance: 1e−11 absolute error for posterior and density fields, exact counts
and ρ, 3e−4 for σ and 2e−5 for graph weights. NumPy host and WASI output
are not required to be byte-identical: their float32 graph weights differ.

## Reconstruct the source closure

Supply byte-exact checkouts in `INPUT/{pymc,numpyro,hdbscan,umap}/` at the four
commits above. Only the 11 files named in [sources.json](sources.json) are
needed. [build.py](build.py) verifies the original Git objects and SHA-256s,
extracts the selected functions without executing them, removes optional
import paths, and adds all four upstream licences and the provenance manifest
to the ZIP. No network access or native compilation is part of the recipe.

```sh
python3 -IB build.py "$INPUT" project.zip
# 9f48176cd38ca2a4dc253eb13ee35706da30571b7b1c4d1d6595c255af82db8b
python3 -IB oracle.py --variate-check
python3 -IB fixed.py project.zip | python3 -IB oracle.py --host
```

Host checks used Python 3.12, NumPy 2.3.5 and SciPy 1.17.0. They are not
the WASI run. With the pinned archive pair A, Node.js 24 and a **new** receipt
directory, an explicitly authorised new guest takes:

```sh
node run.mjs "$PAIR_A_DIR" project.zip "$NEW_DIR"
python3 -IB oracle.py "$NEW_DIR/terminal.json"
```

The runner checks the loader, shim, runtime pair, source and mount before
creating a start marker. A missing terminal after that marker is an unknown
outcome; do not automatically retry. The archive binaries are not included.
