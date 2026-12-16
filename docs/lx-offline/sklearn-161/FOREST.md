# Regression forests and tree attribution in offline LX

**One offline LX WASI job passed.** It trained a 24-tree
`sklearn.ensemble.RandomForestRegressor` (1.6.1), predicted 24 rows,
then called `shap.TreeExplainer(model).shap_values(X)` (0.47.2)
on 16 rows with the upstream CPU extension. This is a scoped port, not
a complete distribution or a hosted deployment.

[Start](forest-api/started.json) · [Terminal](forest-api/terminal.json) ·
[Project check](forest-project-check.json) · [Native admission](forest-admission.json)

| Checked offline | Result |
| --- | --- |
| Training | 128 rows, 3 features; 709 split choices checked |
| All predictions | 24, including 8 held out; max absolute error 1.78×10⁻¹⁵ overall and on held-out rows |
| Tree SHAP | 48 contributions vs. direct enumeration; max absolute error 4.44×10⁻¹⁵ |
| Additivity | max absolute error 7.11×10⁻¹⁵ |
| Historical Linux check | same top feature (0); largest difference in mean absolute attribution 8.88×10⁻¹⁶ |
| Resources | 560,585,644 of 650,000,000 fuel; 3,712 bytes stdout; 6,265 ms including module compilation and audit |
| Termination | exit 0, empty stderr, no interruption |

The terminal's `shap_package: false` and
`reference_uses_python_tree_explainer: false` describe the **independent
verifiers**. They reconstruct the result without SHAP. The guest itself
uses the [packed Python entry point](pack_tree_api.py) and checks the
module origins, including the statically linked `shap._cext`. To inspect
the baseline, predictions and contributions without a build or a new fit,
run this from the directory containing this file:

```sh
python -IB verify_tree_api.py forest-job.json forest-api/terminal.json
```

## Runtime and scope

The [metered command](forest-meter/link-result.json) contains 33,210,220
bytes (344,212 bytes below 32 MiB), with 35,099 function entries and
73,749 loop entries audited. All 42 WASI signatures match the classical
reference. Linear memory has 640 initial and 1,536 maximum pages (40
and 96 MiB). These are configured limits, not observed peak memory.
Fuel counts instrumented operations, not elapsed CPU seconds.

[Host controls](forest-preflight.json) passed seven tests using
scikit-learn 1.8.0. For the 24-tree fixture, the independent checker
audited 709 splits; maximum prediction error on eight held-out rows was
1.78×10⁻¹⁵. Its path-based mathematical reference matched the historical
three mean absolute attributions to 1.34×10⁻¹⁵. These are host checks,
not measured performance of a 1.6.1 WASI fit or the native SHAP kernel.

Use this profile for **finite, dense, single-output regression**. It builds
a separate CPython 3.15.2 WASI command; it changes neither the existing
[classical profile](CLASSICAL.md) nor a hosted Site. Do not treat this
as the entire scikit-learn distribution or SHAP Python package.

## What to run

- [forest-job.json](forest-job.json) supplies the original 128×3 training
  matrix, scalar targets, seed 7, 24 estimators and depth 5. The first 16
  queries are the historical interpretation rows; the last eight are new,
  held-out inputs drawn after training data generation.
  [Regenerate the input](forest_fixture.py) with NumPy 2.3.5, or use
  the checked JSON. This is the [legacy analysis](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_analysis.py).
- To change the data, retain `model: "forest"` and use 2–128 train rows of
  1–8 features, an equal number of scalar targets, 1–24 queries of the same
  width, an integer seed from 0 through 4294967295, 1–24 trees and depth
  1–5. Use JSON numbers with absolute value ≤10⁸. No missing values,
  user-supplied code, weights, pickles or model files. The JSON limit is
  64 KiB. These are *input ceilings*, not a guarantee that every such
  dataset finishes within the fuel cap.
- [forest_job.py](forest_job.py) uses the original
  [RandomForestRegressor](https://github.com/scikit-learn/scikit-learn/blob/1.6.1/sklearn/ensemble/_forest.py)
  to train and predict, with one job. Only the regressor is exported from
  the ensemble mount. The packed source keeps the original fit, predict,
  bootstrap and tree construction; unrelated estimators and their
  top-level imports are omitted. The optional out-of-bag score import is
  delayed; OOB scoring is not included. All five [decision-tree native
  kernels](https://github.com/scikit-learn/scikit-learn/tree/1.6.1/sklearn/tree)
  use the pinned upstream source, not a NumPy-only prediction surrogate.

## Reproduce

Use the [archived toolchain setup](README.md) and
[classical project ZIPs](CLASSICAL.md). `FOREST_SRC` is a checkout with
the [scikit-learn 1.6.1](https://github.com/scikit-learn/scikit-learn/tree/1.6.1)
files at `sklearn/…`, plus [SHAP v0.47.2](https://github.com/shap/shap/tree/v0.47.2)
`shap/cext/_cext.cc`, `shap/cext/tree_shap.h` and its root `LICENSE`
copied to `shap/LICENSE`. See [forest pins](forest-pins.json) and
[native pins](forest-native-pins.json). No Windows or Linux Python wheel
is loaded into the guest.

```sh
python -IB test_forest.py "$FOREST_SRC" classical/project.zip classical/dependencies.zip
python -IB build_forest.py "$LX_BUILD" "$SKLEARN_SOURCE" "$FOREST_SRC" "$WABT_BIN" forest-link --support "$RECIPES/cvxpy-osqp" --shap-kernel
```

The first command above runs host controls only; it packs the 193,939-byte,
48-member project twice and checks byte identity. To save this input
without launching a guest:

```sh
python -IB pack_forest.py "$FOREST_SRC" classical/project.zip classical/dependencies.zip forest-job.json forest-project.zip
```

The builder verifies 312 link inputs, 29 NumPy headers, compiler
and source pins. The build command defaults to a dry run. For a new
build, use a fresh output directory and append `--build` once. See the
separate metering step below for this specific artifact. The recipe uses the
existing Cython 3.3.0 shared utility, the WASI NumPy headers, and renames
the initialiser of `sklearn.utils._random` at compile time to avoid the
CPython built-in name. The [host reference](test_forest.py) was run using
scikit-learn 1.8.0; this does **not** stand in for guest 1.6.1.

## How the native meter works

The original [builder](build_forest.py) compiles the 13 extension
modules, then links a 32,774,599-byte command. In this run its original
whole-module WAT conversion returned no module header (see the
[original terminal](forest-link/link-result.json)). This is a failed
metering attempt, **not** a successful build receipt. Do not retry an
unknown build. The additional step below accepts only the exact
completed compact artifact:
`5f2b988e595418567a77dd3e7db6149ec169ab3c8120a948432155e14196f520`.
It neither rebuilds extensions nor modifies the original directory.

[Binary metering](meter_forest.py) uses the pinned WABT 1.0.39
[reader](forest_marks.cpp) to locate the end of each local declaration
list and each loop block type. The [first reader check](forest-meter-history.json) failed closed on
an exception-reference local ([terminal](forest-meter-control/link-result.json)).
The [next check](forest-meter-check/link-result.json) stopped before
reading offsets: the [prior script](https://github.com/Unjuno/Lx/blob/b34146c4400da43efd97043ee9080234b768ae94/docs/lx-offline/sklearn-161/meter_forest.py)
hashed a path instead of its contents. The corrected script hashes the
reader bytes. It then passed using the unchanged compact file.

The corrected auditor includes WABT's `0x69` exception-reference local,
alongside numeric and vector locals. Its validation requires the existing
[classical metered reference](link-result.json), including the exact
fuel calls at 35,808 function entries and 74,023 loops. It inserts the
same decrement operation and audits the resulting binary again. It
also checks the imported names **and** signatures, exports, memory
limits and V8 validation. A compact, unmetered file must never be used for jobs.

```sh
python -IB meter_forest.py link forest-link "$WABT_BIN" forest-meter
```

The default is a pin check. On the matching development host, append
`--build` once to create a new metered output directory. The WABT
distribution must include its C++ headers and static library; the
host reader uses the pinned GCC 14 C++ compiler. The optional
`--reader` argument permits reuse of the exact previous reader binary
instead. It does not relax the audit or the resource limits.

Before any execution, admit a completed, metered build with
`node admit_forest.mjs "$PAIR_A_DIR" forest-meter`, then verify the
project and dependency ZIPs through the original LX project loader.
Neither a host result nor a successful link proves a guest result.
Never resubmit an unresolved attempt.

## Run the combined job

Build and admit the metered command as above. Then check the real LX
project loader and ZIP limits without starting any guest:

```sh
node run_forest.mjs tree_api "$LX_REPO" "$PAIR_A_DIR" forest-meter classical/project.zip classical/dependencies.zip forest-api-run forest-job.json "$FOREST_SRC"
```

After both checks pass, append `--run` **once** to the command above
with a fresh destination. A start without a terminal record is not an
invitation to repeat the job. Recover the numbers from the terminal
record without fitting a second time:

```sh
python -IB verify_tree_api.py forest-job.json forest-api-run/terminal.json
```

The project runs one real `RandomForestRegressor.fit` followed by
`predict` and `shap.TreeExplainer(model).shap_values(X)`. Its declared
maximum output is bounded even for a full depth-5 binary tree: 31 splits
of two bytes and 32 single-byte leaves per tree use 2,256 bytes over
24 trees. At most 24 predictions, one baseline and 48 values occupy
584 additional bytes. Two base64 fields plus the JSON envelope and final
newline use at most **3,852 bytes**, below the 4,000-byte cap. This is a
size bound, not a guarantee that every fit will finish within its fuel
or memory limits.

Two other entry points are available for diagnostics. `forest` returns
plain predictions and a witness. `tree_shap` takes that successful
fit-only terminal as a final path argument and calls the native kernel
without refitting. Do not pass a `tree_api` terminal to `tree_shap`.
Only the combined path has a WASI execution receipt here.

## How to audit a result

The [verifier](verify_forest.py) takes the job and its matching terminal
record. Without importing NumPy, scikit-learn or SHAP, it reconstructs the
MT19937 bootstrap draws, sorts each node's observations by its recorded
split feature, recovers the threshold using binary32 features and the
left-child bootstrap count, and derives leaf means from the original
targets. The checked fixture also tests each chosen partition against all
valid alternatives using squared-error loss. Tied optima are allowed.

The preorder witness uses one byte for a leaf or two bytes for a split
(left count, feature). This keeps the tested fit record within the 4,000
byte stdout cap. **Keep input and witness together and private**: the
witness conveys structure from the training data. It is not a general
model interchange format.

The optional split-path second stage reconstructs the same fitted trees without
refitting, then uses the actual [SHAP CPU
extension](https://github.com/shap/shap/blob/v0.47.2/shap/cext/_cext.cc)
with raw output, tree-path-dependent weighting, and no missing values.
The [checker](verify_forest_explain.py) compares every contribution to
direct enumeration of all feature coalitions, not just the sum. It also
checks against the [historical mean absolute
values](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verification-analysis.jsonl).
To bound stdout it explains at most the first 16 rows or 96 feature
contributions, whichever fills first.

That split path does not call `shap.TreeExplainer`. The full upstream
[Python entry](https://github.com/shap/shap/blob/v0.47.2/shap/explainers/_tree.py)
also imports pandas, maskers, Explanation, a base explainer, and SHAP
utility modules. A full import and common execution paths need separate
dependency closure and capability checks, including the Numba-dependent
helpers. The historical x86-64 wheel cannot be used directly here.

## Independent host cross-check (optional)

[The Python reference](crosscheck_pytree.py) uses SHAP v0.47.2
[`pytree.py`](https://github.com/shap/shap/blob/v0.47.2/shap/explainers/pytree.py)
and [exceptions](https://github.com/shap/shap/blob/v0.47.2/shap/utils/_exceptions.py).
It adjusts only a legacy scikit-learn type guard from `.forest` to
`._forest`. The reference returns a fourth bias column; it is not the
public `shap.TreeExplainer` module. From a pinned v0.47.2 source checkout:

```sh
python -IB crosscheck_pytree.py "$SHAP_SOURCE"
```

With host scikit-learn 1.8.0 and pandas 2.2.3, [all 48 values](pytree-host.json)
agreed with the independent coalition reference to 1.16×10⁻¹⁴ absolute.
This test does not use the native extension or launch WASI. The
[other preflight tests](forest-preflight.json) also have no guest starts.

## Scope of the combined TreeExplainer API path

To accept the original `shap.TreeExplainer(m).shap_values(X)` call
without a Linux Python wheel, [the one-job packer](pack_tree_api.py)
assembles a narrow SHAP v0.47.2 source profile. This is **not** a
complete SHAP installation. It takes one fitted regression forest, raw
outputs and finite NumPy rows, with no background data. It keeps the
upstream sklearn node reader, dense tree construction, prediction,
Tree SHAP call, and additivity check. The base initializer retains only
the no-masker path; identity uses the upstream Python function without
its optional JIT decorator. DataFrames, alternate external estimators,
serialization, interactive plots, maskers, approximate explanations and
`Explanation` objects are out of scope. There is no substitute or
fallback for the native CPU kernel.

Use the same `FOREST_SRC` as above, including its SHAP v0.47.2 Python
source tree and license. The first command tests the packer and a
**synthetic wire example** from host scikit-learn 1.8.0; the second
writes a new project ZIP and refuses to overwrite it.

```sh
python -IB test_tree_api.py "$FOREST_SRC" classical/project.zip classical/dependencies.zip
python -IB pack_tree_api.py "$FOREST_SRC" classical/project.zip classical/dependencies.zip forest-job.json --output tree-api.zip
```

[Host controls](tree-api-preflight.json) verified the same 204,399-byte
project twice, 57 members, eight upstream code blocks and five rejected
corruptions. The strict LX loader accepted this ZIP and the unchanged
classical dependency ZIP without starting a guest. Those checks are
separate from the [actual WASI result](forest-api/terminal.json).

To fit the 4,000-byte stdout ceiling, [the decoder](verify_tree_api.py)
reads predictions, a scalar expected value and at most 48 contributions
as little-endian binary64 in one base64 field. A separate witness holds
the choices made in the trees. For this fixture that covers 24
predictions (eight held out) and all 16×3 historical SHAP values. In
general only the first `min(query_count, 16, 48 // feature_count)` rows
are explained.
