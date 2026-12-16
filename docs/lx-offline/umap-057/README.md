# UMAP → HDBSCAN in offline LX WASI

For custom numeric data, see [the bounded project job format](USER-JOBS.md).
A distinct shuffled 60×4 job passed end to end with ARI 1 and all 1,770 pairs verified.

The [historical 96×6 dataset](wasi-job.json) now runs end to end in one
strict LX guest. UMAP 0.5.7's dense neighbor graph and serial Euclidean
layout produce 96×2 coordinates. The verified contrib HDBSCAN 0.8.40
generic fit then labels them and reports membership strengths. Model
fitting does not use the known labels; those are only for the check.

| Check | Measured result |
|---|---:|
| Embedding dimensions | 96×2 |
| Graph edges | 1,176 |
| Trustworthiness at five neighbors | 0.9468986742 (legacy threshold >0.90) |
| Groups | 32 + 32 + 32; no noise |
| Adjusted Rand index | 1.0 |
| Independent pair comparisons | 4,560/4,560 |
| Fuel | 553,015,149 / 650,000,000 |
| Runner-call wall time | 4,533 ms |
| Result | 2,325 bytes; exit 0, empty stderr |

The elapsed time covers the runner call, not the preceding module
compilation, nor hosted latency. The [metered build and loader receipt](NATIVE.md)
are separate from the [one-shot start](wasi-receipt/started.json) and
[actual terminal](wasi-receipt/terminal.json). There was exactly one fit
in the WASI test, and no Site update.

From this directory, recheck the returned coordinates and memberships
without starting a new guest:

```sh
python3 -IB -c 'import json,sys; sys.stdout.write(json.load(open("wasi-receipt/terminal.json"))["result"]["stdout"])' | python3 -IB verify_wasi.py
```

The output contains integer `labels`, along with base64 `embedding`
(192 little-endian float32 values) and `probabilities` (96 little-endian
float64 values). Label ordering is arbitrary; the observer checks
membership up to numbering.

[Recovery](RECOVERY.md) explains how to verify the pinned source and
dependency archives before a build. The active recipe is
`build_fresh_wasi.py` with `run_fresh_wasi.mjs`: it verifies a fresh
link without rebuilding the earlier whole-classical runner. See
[host controls](AOT.md) for the independent graph, RNG and layout checks.

This is a scoped reproduction of the original workflow, not a whole
UMAP/Numba wheel. The fixed path uses dense Euclidean distances, serial
80-epoch layout, random initialization, pinned coefficients for the
legacy spread and minimum distance, and dense generic HDBSCAN. It
does not cover spectral initialization, approximation of large graphs,
out-of-sample transform, arbitrary metrics, GPU, or hosted access.
