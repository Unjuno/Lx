# Original SciPy Kaplan–Meier survival estimates

For time-to-failure studies, observations may end before some units fail. The original SciPy `ecdf(CensoredData(...))` computes survival probabilities from the changing risk set instead of treating those censored units as failures. This candidate covers ordinary observations and right censoring; left or interval censoring, log-rank tests, and plotting are not acceptance targets.

[Source generator](build_sources.py) extracts the unmodified original classes, decorated ECDF entry point, and both ECDF implementations from upstream [e4e854ea](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc). It includes the exact upstream `CensoredData` and confidence-bound helper modules. The only inference-path glue is a restricted previous-step evaluator using NumPy searchsorted in place of importing all of SciPy's interpolation stack. This adapter is not a general `interp1d`.

From this directory, in a temporary copy with `src` empty, fetch `_survival.py`, `_censored_data.py`, and `_common.py` from the above commit's `scipy/stats` directory. Then run `python -IB host_check.py` with host SciPy installed. The generator checks the three input SHA-256 hashes before importing generated code. `python -IB build_sources.py src /tmp/fresh-stats` explicitly emits the exact source files, never a native artifact.

The [independent oracle](oracle.py) counts the risk set and failures directly, computes rational cumulative survival and checks both Greenwood intervals using the standard library's inverse normal CDF. Four cohorts cover same-time events and censoring, all-right-censored observations, same-time final events, and uncensored observations. The tied cohort's survival is exactly 6/7, 4/7, 4/7, 2/7, 2/7. Undefined log-log or terminal confidence bounds retain SciPy's NaN semantics rather than quietly becoming zero. The test also compares finite-time evaluator outputs with the original installed `interp1d` path.

[Receipt](host-reference.json): generated sources passed on host SciPy 1.17.0. The host check did not build native code or change Sites. No general stats or interpolation compatibility is claimed.

## Ordinary offline LX job

Use the same pinned upstream sources for the overlay. From the repository root:

```sh
p=docs/lx-offline/kaplan-meier
work=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile integration
mkdir "$work/src"
rev=e4e854eaa8f18d807cd3496028e257e36caa93cc
for f in _survival.py _censored_data.py _common.py; do
  curl -fLsS "https://raw.githubusercontent.com/scipy/scipy/$rev/scipy/stats/$f" -o "$work/src/$f"
done
python3 -IB "$p/build_sources.py" "$work/src" "$work/runtime/integration-base.zip" "$work/km.zip"
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$work/prepared" \
  --request-id public-v38-km-once --runtime-build "$(node "$gate" --scipy-kaplan-meier --runtime-build)"
node "$gate" --scipy-kaplan-meier "$work/runtime/ode.wasm" "$work/km.zip" "$work/runtime/loader.mjs" "$work/prepared"
```

Omitting a durable start ID runs admission only, not a guest. [Preflight](preflight.json) is pinned to the compact public WASI core, 14,968,017-byte overlay `ae5bf1c1…` and 5,138-byte project `d4cd6639…`. The data-only workload returns survival, complements, risk sets, failure counts, step queries and both pointwise 95% Greenwood interval methods. Undefined bounds are represented by JSON `null`, not zero. No extrapolated hazard, left/interval censoring or derived population survival claim is supported.

## Measured offline acceptance

One actual public WASI guest ran SciPy 1.18.1 through the repository MCP route. The [terminal](terminal.json) records 2.262 s and 332,165,320 of 650,000,000 fuel, successful stop, and identical reads of the same job without rerunning. Every risk-set and death count was exact; all four cohorts matched independently checked survival, CDF evaluation and both interval endpoints within 1.111e-16. The tied cohort matched 6/7, 4/7, 4/7, 2/7, 2/7. No changes were made to hosted Sites.
