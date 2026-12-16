# HDBSCAN density clustering in offline LX

**Two verified offline fits.** Given numeric rows, this LX profile finds
clusters without a supplied cluster count. It returns one label and
membership strength per row. A label of −1 denotes noise; the strength
is not a calibrated probability of class correctness.

The [legacy analysis](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_analysis.py)
fits [hdbscan 0.8.40](https://github.com/scikit-learn-contrib/hdbscan/tree/f0285287a62084e3a796f3a34901181972966b72).
The original [96-row example](hdbscan-job.json) asks for three dense
clusters with minimum size 10 and four neighbors. A second,
[shuffled 68-row example](hdbscan-noise.json) tests one compact group,
a surrounding ring, and four isolated observations. Labels are used
only for scoring, never for fitting.

## What ran

Both metered guests exited 0 with empty stderr. The independent checks
matched the entire partition up to cluster numbering, all four noise
flags and all 164 membership strengths. Each adjusted Rand index was 1.

| Data | Result | Max absolute error in strength | Fuel | Run time | stdout |
|---|---|---:|---:|---:|---:|
| [96 points](hdbscan-job/terminal.json) | 32 + 32 + 32, no noise | 4.43e−13 or less | 542,634,511 | 4,113 ms | 1,276 B |
| [68 points](hdbscan-noise/terminal.json) | 22 center + 42 ring + 4 noise | 1.78e−15 or less | 542,428,582 | 4,382 ms | 928 B |

Time covers the runner call after module compilation and before host
validation. These are local measurements, not hosted latency. Each
guest used a fuel cap of 650,000,000, a 96 MiB linear-memory ceiling
and an output bound of less than 4,000 bytes.

To check the saved results with Python's standard library, from this
directory:

```sh
python3 -IB verify_hdbscan.py hdbscan-job.json hdbscan-job/terminal.json
python3 -IB verify_hdbscan.py hdbscan-noise.json hdbscan-noise/terminal.json
```

To read the actual labels and strengths, which follow input order:

```python
import base64, json, struct
from pathlib import Path

receipt = json.loads(Path("hdbscan-noise/terminal.json").read_bytes())
out = json.loads(receipt["result"]["stdout"])
labels = out["labels"]
raw = base64.b64decode(out["probabilities"], validate=True)
strengths = struct.unpack(f"<{len(labels)}d", raw)
print(list(zip(labels, strengths)))
```

## Source path

The [source pins](hdbscan-pins.json) cover the upstream Python fit,
Cython reachability, single-linkage and cluster-selection code, license
and version declaration. [Extraction](hdbscan_sources.py) keeps the
generic, dense, precomputed path and full hierarchy kernel. It removes
the vector variant and other metric backends, not the dense numeric
kernels. This is **not** the legacy automatic tree dispatch. Instead,
[the entry](hdbscan_job.py) calculates the dense Euclidean matrix with
scikit-learn 1.6.1, passes it to `hdbscan.HDBSCAN(...).fit`, and reports
the labels, membership probabilities and optional adjusted Rand index
(ARI). No Linux wheel, KD/Ball tree, out-of-sample prediction, sparse
distance matrix, branch discovery or UMAP is provided by this profile.

## Check inputs and references

From this directory, use the [classical project archives](CLASSICAL.md),
the [scoring sources](SCORES.md), and the pinned hdbscan checkout above.
`SKLEARN_SOURCE` must contain the pinned `sklearn/metrics/cluster` files.
`HDBSCAN_SOURCE` is the root of the hdbscan repository.

```sh
python3 -IB test_hdbscan.py "$HDBSCAN_SOURCE" "$SKLEARN_SOURCE" classical/project.zip classical/dependencies.zip
python3 -IB pack_hdbscan.py "$HDBSCAN_SOURCE" "$SKLEARN_SOURCE" classical/project.zip classical/dependencies.zip hdbscan-job.json --output density.zip
```

The packer accepts data, not user code: set `model` to `"hdbscan"` and
pass 4–128 distinct rows of 1–8 finite numeric features in `points`
(magnitude ≤10⁸). Use integer `min_samples` in 1…n−1 and
`min_cluster_size` in 2…n. Optional `truth` contains one label −1…127
per row. The JSON limit is 64 KiB. Inputs must remain distinct when
evaluating Euclidean distances; the guest rejects numeric collisions.
The full distance matrix uses quadratic memory, so these are ceilings,
not a promise of execution for every dataset.

[Host controls](hdbscan-preflight.json) use the separate scikit-learn
1.8.0 brute-force implementation as a comparison only. Its
`min_samples` includes the sample itself, so the control uses one more
than the contrib package. Both examples matched their expected
partitions (ARI 1). Each packer run reproduced the same ZIP bytes, and
each control rejected nine bad inputs and six corrupt responses.

[The independent checker](verify_hdbscan.py) counts matching observation
pairs directly and reconstructs all 164 fixture probabilities. For each
pair, its mutual-reachability distance is the maximum of the two core
distances and the Euclidean distance. The checker sweeps the complete
graph in distance order. In these two examples only, every inlier group
forms before a cross-group edge and has no split into two surviving
groups. The noise points detach before the real groups separate. If
point i first joins a component of sufficient size at distance tᵢ, its
probability is min(tⱼ)/tᵢ within that group; noise gets zero. The
checker verifies the geometric assumptions rather than applying this
formula to arbitrary data. For other inputs it checks structure, ranges
and ARI when ground truth is present, not the entire clustering.

## Reproduce the offline fit

The stored checks above need no build. A fresh run additionally requires
the archived LX runtime, pinned build inputs and classical archives from
[CLASSICAL.md](CLASSICAL.md). In particular, `link` must contain the
metered reference and six helper objects. The [input manifest](hdbscan-inputs.json)
identifies those objects and three new Cython kernels. Build the pinned
WABT 1.0.39 [reader](forest_marks.cpp) or reuse its verified executable.
The build checks the reader's hash and requires at least 192 MiB of free
scratch space. Neither the toolchain nor the resulting binary is included.

```sh
WABT_ROOT="$(dirname "$WABT_BIN")"
g++ -std=c++17 -O1 -I "$WABT_ROOT/include" forest_marks.cpp "$WABT_ROOT/lib/libwabt.a" -o forest_marks
python3 -IB build_hdbscan.py "$LX_BUILD" link "$HDBSCAN_SOURCE" "$RECIPES/cvxpy-osqp" ./forest_marks density-work density-records
```

The default checks inputs without linking. Add `--build` once to the
last command with fresh output directories. This [build](hdbscan-link/link-result.json)
produced a 33,168,028-byte module. The [meter](meter_forest.py) checked
all 35,041 function entries and 73,611 loop entries. Never run an
unmetered intermediate.

```sh
node run_hdbscan.mjs "$LX_REPO" "$PAIR_A_DIR" density-records density-work classical/project.zip classical/dependencies.zip new-result hdbscan-job.json "$HDBSCAN_SOURCE" "$SKLEARN_SOURCE" --admit
```

The [runner](run_hdbscan.mjs) validates the project and the pinned
native build without starting a guest in `--admit` mode. Replace
`--admit` with `--run` for one fit. A different dataset requires its
own fresh result directory. Keep the input with its receipt. If a
start lacks a terminal record, resolve its status before proceeding.
The [96-row admission](hdbscan-job/admission.json) and
[68-row admission](hdbscan-noise/admission.json) are separate from
their [first](hdbscan-job/started.json) and [second](hdbscan-noise/started.json)
starts and the two terminal records above.

## Reuse with other analyses

A precomputed embedding can supply `points` if it meets the same
bounds. This shares the classical profile's validation and dense
Euclidean distance code, plus [cluster scoring](SCORES.md). It does
not compute the embedding. [UMAP 0.5.7](https://github.com/lmcinnes/umap/blob/9fc083b71eb9c6879bf36aee9409bfa7d6881fe1/umap/umap_.py)
would require separate coverage for neighbor search, curve fitting
and layout optimization. Neither UMAP nor a live Site was tested here.
