# Score and explain exported regression trees in LX

An offline LX guest scored genuine JSON exports from XGBoost CPU **3.0.2** and
LightGBM **4.6.0**, including rows with missing values, and computed raw-score
feature contributions using five functions from [SHAP 0.47.2's Python Tree
SHAP](https://github.com/shap/shap/blob/v0.47.2/shap/explainers/pytree.py).
No Linux process, network service or native booster is needed for **scoring**.
The JSON adapters and prediction traversal are LX code. The kernel is upstream
Python, not a reimplementation. This is not training, full package compatibility,
the historical random-forest acceptance test, or a production/Sites test.

## Try it

From this folder, `node verify.mjs` (tested with Node 24) checks the retained
inputs, result and all scalar comparisons without running a guest. The optional
`python3 -IB test_trees.py` runs six host tests with NumPy. To score your own
reviewed numeric regression dump in a Python profile containing NumPy and the
two files `lx_trees.py` and `tree_shap.py` (keep `SHAP-LICENSE` with the code):

```python
import json
from pathlib import Path
from lx_trees import score_export

case = json.loads(Path("xgb-interaction.json").read_text())
result = score_export("xgb", case["model"], [[2, 1], [None, 0]])
print(result["score"])  # [2.4066667556762695, -1.1541666984558105]
print(result["contributions"][0])  # [feature 0, feature 1, expected value]
```

Pass JSON from `json.loads(booster.save_raw(raw_format="json"))` for XGBoost
or `booster.dump_model()` for LightGBM (use `"lgb"`). Pass feature columns in
training order. A row's contributions, including the last bias term, sum to
the raw prediction within rounding error. These are tree-path-dependent
attributions, not causal effects.

## What ran

| Native reference | Queries | Max score error | Max error, contribution or bias | Max additivity error |
|---|---:|---:|---:|---:|
| XGBoost, legacy | 4 | 0 | 3.29e-8 | 5.22e-8 |
| XGBoost, interaction | 9 | 0 | 2.18e-7 | 1.20e-7 |
| LightGBM, legacy | 4 | 0 | 0 | 1.12e-16 |
| LightGBM, interaction | 9 | 0 | 2.23e-16 | 4.45e-16 |

Errors are rounded up. Reference generation used the pinned native boosters on
the **host only**, never in LX. `build_fixture.py` repeats [the two original
four-row training cases](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py)
for five rounds. Each additional two-round fixture uses ten training rows and
nine queries including missing values, asymmetric covers, repeated splits and
threshold cases. Native `predict`, `pred_contribs=True` (XGBoost), and
`pred_contrib=True` (LightGBM) are the independent references.
`run.mjs` strips all reference fields before passing the six read-only files.
All **26** predictions matched exactly; all **70** feature/bias terms matched
within absolute tolerance (1e-6 XGBoost, 1e-12 LightGBM). The single archived
CPython 3.15.2 WASI job used 102,368,129 of 650,000,000 fuel, 2,043 stdout
bytes, no stderr, exit 0. Observed call duration was 1,043.406 ms on one host
excluding module compilation. It is not a service-level guarantee.

An independent standard-library check enumerates every feature coalition and
permutation without using the scoring code or recursive SHAP kernel:

```sh
python3 -IB verify_coalitions.py . --terminal terminal.json
```

It matched all 26 scores and 70 attributions including bias (maximum absolute
differences 1.20e-7 and 4.45e-16 respectively). XGBoost accumulates predictions
in binary32; this independent check uses a high-precision sum of leaf values.

## Scope and limits

* XGBoost: scalar numeric `gbtree`, `reg:squarederror`, binary32 input,
  split and sequential accumulator, strict `<`, Hessian cover. LightGBM:
  unweighted scalar `regression` v4 dump with constant leaves, row-count
  cover and inclusive `<=` split. One binary64 step converts that split to
  the kernel's strict predicate. LightGBM dump values already include shrinkage.
* Use finite numeric JSON values or `null` for missing. LightGBM missing rows
  require `NaN` split policy throughout. No zero-as-missing, categorical,
  multiclass, DART weighting, custom objectives, per-row base margins or
  early-stopping slicing. Use only reviewed, supported exports. The decoder
  does not validate arbitrary or untrusted models.
* Bounds: 64 trees, depth 12, 511 nodes/tree, 64 columns, 128 rows per call.
  These are rejection bounds, **not** a guarantee that every such problem
  fits the guest. This runner caps workspace files at 8 KiB each, six files,
  Python code at 16 KiB and stdout at 4,000 bytes. Reduce queries or split
  model work before these limits. No automatic retry after an unknown exit.
* The locked boosters contain ELF64 x86-64 native libraries, not WASI modules.
  Neither booster nor the full SHAP package was imported in the guest.
  `tree_shap.py` contains all five top-level functions from the pinned source,
  verified AST-identical; class wrappers, pandas, native code and package
  imports are excluded. See [provenance](provenance.json) and [license](SHAP-LICENSE).

## Reproduce

An independently prepared native oracle environment matching `provenance.json`
can generate fresh reference files via `python3 -IB build_fixture.py NEW_DIR`.
It is **optional**. The four included JSON files are sufficient for inference.
The archived LX profile is not bundled. To execute a fresh controlled test,
use a previously verified archive matching every entry in `profile.json`:

```sh
out="$(mktemp -d)"
node run.mjs "$ARCHIVED_PROFILE" "$out"
node verify.mjs "$out"
```

An `attempt.json` without a `terminal.json` means stop status unknown. Do not
resubmit. The saved pair in this folder is already terminal and requires no
new execution. A passing receipt verifies this scoped operation only.
