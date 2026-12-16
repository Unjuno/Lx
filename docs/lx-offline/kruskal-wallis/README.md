# Original SciPy Kruskal–Wallis comparison

Compare ranked measurements from two or three independent groups, for example vibration measurements from separate manufacturing lots when normality is not defensible. The test is an omnibus rank test; it is not pairwise attribution, a causal estimate or an exact small-sample p-value. For small samples the chi-square approximation may be poor even when the implementation is numerically correct.

The [source recipe](build_kruskal.py) verifies hashes of SciPy [e4e854ea](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc), carries the complete original axis/NaN decorator module, and extracts unchanged `kruskal`, rank/tie accounting and chi-square tail functions. No replacement statistical implementation is used in the generated profile. The [independent oracle](oracle_kruskal.py) counts midranks by pairwise ordering, computes rational tie correction and a centered quadratic statistic, and compares p-values with the analytic chi-square survival functions for one and two degrees of freedom.

For a clean host check, put `_stats_py.py` and `_axis_nan_policy.py` from the commit's `scipy/stats` directory and `_array_api.py` from its `scipy/_lib` directory under `src`; copy this directory's scripts to that work directory and run:

```sh
python3 -IB build_kruskal.py src khost/scipy/stats
python3 -B host_kruskal.py
```

[Host evidence](host-reference.json) covers the upstream tied example (H=7, p≈0.0301973834), unequal group sizes, identical groups, two-group inference, all-tied undefined inference, and 96 seeded cases with maximum error 1.27e-14. The generated upstream functions use host SciPy 1.17.0's compiled kernel; the host-only test adapts the vendor package location and ignores an unsupported metadata-only argument. That host-only comparison is distinct from the target measurement below.

## Ordinary offline LX job

```sh
p=docs/lx-offline/kruskal-wallis
work=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile integration
mkdir "$work/src"
rev=e4e854eaa8f18d807cd3496028e257e36caa93cc
for f in stats/_stats_py.py stats/_axis_nan_policy.py _lib/_array_api.py; do
  curl -fLsS "https://raw.githubusercontent.com/scipy/scipy/$rev/scipy/$f" -o "$work/src/${f##*/}"
done
python3 -IB "$p/build_kruskal.py" "$work/src" "$work/runtime/integration-base.zip" "$work/kruskal.zip"
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$work/prepared" \
  --request-id public-v38-kruskal-once --runtime-build "$(node "$gate" --scipy-kruskal --runtime-build)"
node "$gate" --scipy-kruskal "$work/runtime/ode.wasm" "$work/kruskal.zip" "$work/runtime/loader.mjs" "$work/prepared"
```

The last command performs [zero-instance admission](preflight.json), not execution. The original SciPy functions receive two or three bounded independent groups; the exact tied ranks, tie factors and H are recorded by the independent rational verifier. All-tied samples yield `state:"undefined"` and null H/p-value. No host-version adapter is included in the target overlay.

## Measured offline acceptance

One actual public WASI guest executed original SciPy 1.18.1 through repository MCP. The [terminal](terminal.json) records 2.518 s and 333,235,976 of 650,000,000 fuel, one observed stop, and two identical reads of the same result. Four finite statistics and their chi-square tails matched the independent rational/analytic reference within 4.885e-15. The tied example verified H=7, p≈0.0301973834, and the all-tied fixture returned explicit nulls. No hosted change and no guest replay.
