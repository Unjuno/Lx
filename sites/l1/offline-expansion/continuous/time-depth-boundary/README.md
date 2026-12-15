# Time versus depth: combined v56 fuel boundary

**Local WASI: stopped at the fuel limit.** One archived CPython 3.15.2
invocation exhausted 650,000,000 fuel after 4,420.59 ms excluding WASM
compilation. [Exit 124](terminal.json) is a recorded terminal state,
not a timeout estimate. The [runner](run.mjs) wrote it before its
success assertion failed. No Site call or automatic retry took place.

The [fixture](time_depth.py) wrote a single JSON object only after the
last component. Both streams were empty. No library can be credited
with a successful import or operation from this attempt, and the
particular step consuming the budget is unknown. The 96 MiB linear
memory maximum is a cap, not a measurement.

## Check the saved evidence

Run `python3 -IB verify_stop.py`. This checks the start/stop linkage,
pinned sources, negative terminal and [separate host output](host-only.json).
It does not run WASI. The unmodified [positive oracle](verify.py)
deliberately rejects the stopped guest and is not the stop verifier.
For the exact archive and loader see [v56 reconstruction](../plot-heatmap/).

The host control used the same fixture but **different package versions
and runtime**. It checks six API operations, one data resource and one
class import. The time samples and depth grid are fixed inputs to
independent checks, not outputs chained through all eight dependencies.

| Native host only | Independent expectation |
| --- | --- |
| python-dateutil 4.0.0 | 0, 3,600, 7,200 and 10,800 elapsed seconds from offset-labelled timestamps |
| pytz 2026.6 | The repeated 01:30 in New York on 2024-11-03 has distinct offsets −04 and −05 |
| tzdata 2026.6 | TZif data via standard-library ZoneInfo; folds 0, 0, 1, 0. Data access, not a computational API |
| contourpy 1.3.3 | Intersections of 4x + 8y = 11 with grid lines, five exact vertices |
| kiwisolver 1.4.9 | Horizontal spacing 40, vertical spacing 80 and height 180 |
| fontTools 4.61.1 | Five points mapped to (40x + 12, 170 − 80y) and recovered exactly |
| joblib 1.5.3 | The same int32 3 × 4 grid recovered from a trusted in-memory buffer, no external pickle |
| threadpoolctl 3.6.0 | Import of ThreadpoolController only, no scan or thread setting |

A fresh native host trace of pytz 2026.6 counted 597 calls to
`resource_exists` for the public named-zone lookup. Loading just the
archived New York TZif through `pytz.tzfile.build_tzinfo` gave the same
four timestamps with zero such calls. This suggests a narrower diagnostic;
it does **not** identify the stage that exhausted WASI fuel.
