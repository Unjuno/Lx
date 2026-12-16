# Original SciPy exact binomial inference

The bounded [fixture](example.json) uses the original `from scipy.stats import binomtest`, returning a binomial test p-value and exact and Wilson confidence intervals. One–eight cases, 1–64 trials, and all three alternatives are supported. The test assumes independent Bernoulli trials with a common success probability. The namespace intentionally exposes only this inference entry point; it does not provide the rest of scipy.stats.

The overlay uses six unchanged upstream files from SciPy commit [e4e854ea](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc). Two small LX package initializers expose binomtest and its original elementwise optimizer dependency. There are no replacements for the inference or root-finding implementations. The prior public core already supplies binomial ufuncs and the array API helpers.

```sh
set -eu
work=$(mktemp -d)
profile=docs/lx-offline/binomtest
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile integration
src="$work/source"; mkdir -p "$src/stats" "$src/optimize"
rev=e4e854eaa8f18d807cd3496028e257e36caa93cc
for f in stats/_binomtest.py stats/_common.py optimize/elementwise.py \
         optimize/_elementwise.py optimize/_bracket.py optimize/_chandrupatla.py; do
  curl -fLsS "https://raw.githubusercontent.com/scipy/scipy/$rev/scipy/$f" -o "$src/$f"
done
python3 -IB "$profile/build_overlay.py" "$work/runtime/integration-base.zip" "$src" "$work/binomtest.zip"
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$profile/project_tool.py" prepare "$profile/example.json" "$work/prepared" \
  --request-id public-v38-binomtest-once --runtime-build "$(node "$gate" --scipy-binomtest --runtime-build)"
node "$gate" --scipy-binomtest "$work/runtime/ode.wasm" "$work/binomtest.zip" \
  "$work/runtime/loader.mjs" "$work/prepared"
```

The overlay must hash to `82d2c2a1c1dacf6538ac1438a66e7a436831f15d28eca57afb3c23f6929be165`. Follow the [normal project submission and saved-result certification route](../integration-project/README.md), using this profile's project_tool.py. The standalone certifier uses finite-binomial sums and multiprecision bisection independently of SciPy. It checks the published example, exact symmetric p-value ties, both one-sided alternatives, zero/all successes, and degenerate null probabilities 0/1.

[Host evidence](host-reference.json) is from SciPy 1.17.0; it does not prove target imports. [Preflight](preflight.json) validates the exact upstream 1.18.1 overlay and instantiates no guest. The [offline terminal receipt](terminal.json), linked to the [one-shot start](started.json), verifies SciPy 1.18.1 actually loaded `scipy.stats._binomtest`: all eight cases passed, with maximum absolute disagreement across test p-values, proportions and confidence endpoints of `3.669e-16` against the independent oracle. The public WASI guest took 3.245 s and 343,072,118 of 650,000,000 fuel. The repository worker accepted one job, ran one callback and one guest, observed terminal exit, and returned the same saved result on both reads. Hosted Sites were not changed; this is not a claim about other `scipy.stats` imports.
