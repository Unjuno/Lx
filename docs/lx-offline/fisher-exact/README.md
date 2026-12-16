# Original SciPy Fisher exact test for 2×2 tables

Use this offline LX fixture for fixed-margin association tests with independent counts, including small samples and zero cells. It returns a p-value and the sample odds ratio, kept explicitly undefined or infinite where appropriate. It does not estimate a conditional odds ratio, implement Monte Carlo/permutation inference, or support larger tables. LX accepts 1–8 tables per project, integer counts 0–64, and total count at most 128.

Fisher was prioritized over rank-based tests because the [[1,9],[11,3]] contingency table reproduces the legacy calculation and the existing public WASI binary contains SciPy's three hypergeometric kernels. Mann–Whitney and Wilcoxon would require broader rank, resampling, NaN/axis and distribution code. This profile mechanically extracts the pinned SciPy `fisher_exact` function including its decorator, `SignificanceResult`, its binary-search helper, and three scalar distribution methods from upstream [e4e854ea](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc). LX only adds the import namespace, a narrow distribution support adapter and an explicit error for non-2×2 or custom-method requests. No independent computation is used to produce the result.

```sh
set -eu
work=$(mktemp -d)
p=docs/lx-offline/fisher-exact
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile integration
mkdir "$work/src"
rev=e4e854eaa8f18d807cd3496028e257e36caa93cc
for name in _stats_py.py _discrete_distns.py _binomtest.py; do
  curl -fLsS "https://raw.githubusercontent.com/scipy/scipy/$rev/scipy/stats/$name" -o "$work/src/$name"
done
python3 -IB "$p/build_overlay.py" "$work/runtime/integration-base.zip" "$work/src" "$work/fisher.zip"
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$work/prepared" \
  --request-id public-v38-fisher-exact-once --runtime-build "$(node "$gate" --scipy-fisher-exact --runtime-build)"
node "$gate" --scipy-fisher-exact "$work/runtime/ode.wasm" "$work/fisher.zip" "$work/runtime/loader.mjs" "$work/prepared"
```

The last command omits the durable START argument, so it admits inputs without instantiating a guest. The expected overlay SHA-256 is `a669482d2382e4b2c33079734090c13de585bdc2710f98e7bd43b3bfd97afff3`. [Host evidence](host-reference.json) compares the extracted function using host SciPy 1.17.0 native ufuncs to independent integer enumeration of all fixed-margin tables. The legacy p-values are exactly `41/14858` (two-sided), `41/29716` (less), and `29715/29716` (greater); the probe also covers the opposite tail, equal modes, zero cells and an all-zero margin. Exhaustive host check: 1,875 cases. The [preflight](preflight.json) admitted the pinned project with zero guest starts. The [terminal](terminal.json) preserves one guest (exit 0; stop observed), with two identical saved-job reads and no replay. The guest ran genuine SciPy 1.18.1 in 2.482 s using 331,394,876 of 650,000,000 fuel. The original harness returned nonzero only because the local staging checkout omitted the shared entry for host certification. After restoring that exact entry from the same checkout, the [standalone certificate](certificate.json) verified the preserved same-job output without another guest: 8/8 oracle comparisons passed, maximum absolute error `5.896e-18`. Hosted Sites and all other `scipy.stats` APIs are outside scope.
