# Use your own numbers with scikit-learn 1.6.1 in offline LX

**Both example files passed the independent checks on the offline WASI build.**
No Site was updated. The times include module compilation.

| Input | Predictions | Fuel / 650,000,000 | Time | Receipts |
|---|---|---:|---:|---|
| GaussianNB | `[-1,2,-1]` | 542,121,414 | 4.679 s | [start](gaussian-data/started.json) / [terminal](gaussian-data/terminal.json) |
| KMeans | `[0,1,0,1]` | 543,935,771 | 4.533 s | [start](kmeans-data/started.json) / [terminal](kmeans-data/terminal.json) |

The Gaussian posteriors agree with the closed-form calculation to within
1e-12. KMeans found centers `[[0.5,0.5],[5.5,6]]` and weighted inertia 13
in two iterations. These results apply to the examples, not every input.

Start with the [classical setup](CLASSICAL.md), the pinned metered module
from [the link record](link-result.json), and the original
`classical/project.zip` and `classical/dependencies.zip`. This is an offline
runner for that candidate, not a hosted service or a complete scikit-learn
wheel. The ZIPs and compiled runtime are not distributed here.

Copy [gaussian-job.json](gaussian-job.json) to classify new points, or
[kmeans-job.json](kmeans-job.json) to assign them to clusters. Replace
the training rows and queries with your own. Only numeric JSON is accepted;
there is no Python code field. Keep the resulting receipts private if the
data or predictions are sensitive.

```sh
node run_classical.mjs data "$LX_REPO" "$PAIR_A_DIR" link classical/project.zip classical/dependencies.zip my-run input.json
```

The default run checks and packages the input and validates it through the
real LX project bootstrap **without starting the WASI guest**. On a new
authorized run, append `--run` to the same command and supply a fresh
receipt directory. The project is constructed in memory. The terminal
record contains UTF-8 JSON in `result.stdout`. Do not retry a started run
without a confirmed terminal result.

## Input and output

- `train`: 2–128 rows and 1–8 numeric features. `queries`: 1–32 rows in
  the same feature order. Optional `weights`: one positive value per
  training row, from 1e-8 through 1e8. The entire UTF-8 file must fit in
  64 KiB. Absolute numeric values are limited to 1e8.
- `model: "gaussian"`: add `labels` with one integer per row and 2–8
  distinct classes. Returns `classes`, `probabilities` in class order and
  `predictions`. Uses GaussianNB's default smoothing.
- `model: "kmeans"`: add `centers` with 2–8 distinct seed rows. Returns
  fitted `centers`, weighted `inertia`, `iterations` and zero-based
  `predictions`. The algorithm is dense Lloyd, one initialization, seed 3.
- A valid input is not a promise of convergence or resource fit. The fixed
  limits remain 650 million fuel units, 96 MiB WASM memory and 256 KiB per
  compressed project or dependency ZIP. Ill-conditioned inputs, warnings,
  empty clusters or out-of-budget runs may fail.

The packer replaces only the two test entry modules in the verified
classical ZIP with the reviewed [guest entry](lx_model.py) and canonical
`job.json`. The command checks packer, guest and runtime hashes. The host
checks posterior normalization and class decisions, or independently
recomputes weighted squared error and nearest-center assignments. It does
not train a replacement model. `COMPLETED` denotes a clean execution with
consistent output, **not** proof of predictive accuracy. For the two fixed
examples, separate closed-form references are in [verify_examples.py](verify_examples.py).

For continuous targets, use the [weighted least-squares entry](LINEAR.md).
The GaussianNB, KMeans and cluster-score receipts were collected with
[the earlier runner](https://github.com/Unjuno/Lx/blob/f423a0272da3aabf9b21535702a955c24bc28f3c/docs/lx-offline/sklearn-161/run_classical.mjs).
The recorded example verifier intentionally checks that version. The extended
runner preserves the five earlier dry-run identities except its own hash.

## Local checks

```sh
python3 -IB test_pack_job.py
python3 -IB verify_examples.py gaussian-data kmeans-data
```

To materialize a project ZIP without executing it, use
`python3 -IB pack_job.py classical/project.zip classical/dependencies.zip input.json my-project.zip`.
The project entry is `lx_model`, with an empty argument list and the same
unchanged dependencies ZIP. It requires the specific offline native helpers.
