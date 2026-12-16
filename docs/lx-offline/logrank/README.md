# Original SciPy log-rank comparison of two right-censored cohorts

Kaplan–Meier estimates each survival curve; this profile adds the original SciPy test for evidence that two cohorts differ. It uses upstream `logrank`, its result type, the same original ECDF helpers as the [Kaplan–Meier profile](../kaplan-meier/README.md), and original normal-tail routines backed by `scipy.special.ndtr`. It does not compute a hazard ratio, adjust for covariates, handle competing risks or claim p-value calibration for small samples.

The builder extracts exact upstream spans from SciPy [e4e854ea](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc) after checking file hashes. The Kaplan–Meier previous-step evaluator remains scoped to ECDF and is unchanged. The independent oracle reconstructs observed and expected events from raw counts, computes fixed-risk-set finite-population variance as exact fractions, and uses the standard library's erfc for p-values. Identical cohorts, swapping arms, all three alternatives, ties and undefined variance passed on the host. Undefined comparisons retain nonfinite results rather than producing a meaningful p-value.

To reproduce from a fresh temporary directory: copy this profile's `build_logrank.py`, `host_logrank.py`, `oracle_logrank.py` there plus the unchanged `../kaplan-meier/build_sources.py` as `km_builder.py`. Save upstream `_survival.py`, `_censored_data.py`, `_common.py`, `_stats_py.py` from that commit's `scipy/stats` directory in `src`, then run:

```sh
python3 -IB build_logrank.py src km_builder.py lrhost/scipy/stats
python3 -B host_logrank.py
```

[Host receipt](host-reference.json): seven cases, five finite inferential results verified, two correctly undefined. In the tied cohorts the test statistic is 0.2971513958 and the two-sided p-value is 0.7663509273. Host SciPy 1.17.0 provides the native tail kernels; original source spans come from the pinned target version. The host check is distinct from the target run below.

## Pinned ordinary LX project

```sh
p=docs/lx-offline/logrank
work=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile integration
mkdir "$work/src"
rev=e4e854eaa8f18d807cd3496028e257e36caa93cc
for f in _survival.py _censored_data.py _common.py _stats_py.py; do
  curl -fLsS "https://raw.githubusercontent.com/scipy/scipy/$rev/scipy/stats/$f" -o "$work/src/$f"
done
python3 -IB "$p/build_logrank.py" "$work/src" docs/lx-offline/kaplan-meier/build_sources.py \
  "$work/runtime/integration-base.zip" "$work/logrank.zip"
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$work/prepared" \
  --request-id public-v38-logrank-once --runtime-build "$(node "$gate" --scipy-logrank --runtime-build)"
node "$gate" --scipy-logrank "$work/runtime/ode.wasm" "$work/logrank.zip" "$work/runtime/loader.mjs" "$work/prepared"
```

The last step is [zero-instance admission](preflight.json); no guest runs without the durable start argument. Each fixture result includes both arm sizes and total deaths at every observed event time. Zero conditional variance is explicit: `state:"undefined"`, with statistic and p-value both `null`. The independent verifier checks exact risk counts and all five finite and two undefined inference results.

## Measured offline acceptance

One actual public WASI guest ran genuine SciPy 1.18.1 through repository MCP. The [terminal](terminal.json) records a successful observed stop after 2.536 s and 333,678,218 of 650,000,000 fuel, with two identical reads of the same job. All per-event-time arm risk counts and pooled deaths matched exactly. Five finite statistics and p-values agreed with the independent reference to 2.776e-16. Both zero-variance comparisons returned explicit JSON nulls. No replay or Hosted Sites changes.
