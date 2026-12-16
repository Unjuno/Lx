# Data-only LightGBM through a normal LX project

Change only the tables in [example-workload.json](example-workload.json). This packages those data with two reviewed Python source files. Set the ordered feature names and a target column. For each table, the header must match the declared order. Binary features can be JSON `null`, which stays missing rather than becoming zero; regression cells and all labels must be present. Both classes must occur in binary training.

1. Confirm the runtime build and availability of the [bounded WASI LightGBM binding](../../../sites/l1/examples/lightgbm-python-binary-booster/README.md). Do not assume it is in the deployed LX runtime.
2. `python3 -IB project_tool.py prepare workload.json PRIVATE_PREPARED --request-id UNIQUE_STABLE_ID --runtime-build VERIFIED_BUILD_SHA256`. Use `project_tool.py reserve PRIVATE_PREPARED` before the single allowed submission; this is an exclusive local record, not a submit operation. Pass the staged arguments once to `runner_dataset_put`, then `runner_project_run`. Save the authenticated structured acknowledgment as `accepted.json`, then `project_tool.py bind PRIVATE_PREPARED accepted.json` to preserve the acknowledged job ID and exact reply.
3. Read the original ID with `runner_result` and save its structured terminal as `result.json`. `python3 -IB project_tool.py certify PRIVATE_PREPARED accepted.json result.json PRIVATE_CERTIFICATE` checks the immutable local binding, original job, request, runtime, project, observed stop, output and model digest. A lost **result** reply is read-only recoverable once the accepted job is bound. This pinned worker does not support read-only request-ID lookup: if the **submit** acknowledgment was lost before its job ID was captured, leave it unresolved and never replay. Keep these local records and caller data private; the checks bind trusted replies, not arbitrary edited local files.
4. `python3 -IB project_tool.py reload-request workload.json PRIVATE_CERTIFICATE > reload.json` prepares a new data-only prediction request. Use `prepare --from-fit PRIVATE_CERTIFICATE` and a new ID. You may replace the prediction rows, not the fit provenance, model digest or feature order.

One or two serial CPU LightGBM binary/regression jobs per project. 32 KiB of input JSON; 4–1,024 train and 1–128 prediction rows, 1–32 features and the same native model bounds. Some combinations of models and rows exceed the bounded response: use smaller trees or fewer rows. It rejects rather than truncates. No dependencies, caller code, extra data mounts, or production changes.

The pinned [project preflight](project-preflight.json) exercises the real repository worker in process with simulated storage. It admitted the unchanged WASM and readonly project loader, with zero guest starts. This is an offline build and not a hosted capability claim.

## Read-only recovery, independently tested

The [host route audit](route-recovery-host.json) exercises the same pinned worker entry, project loading and ledger with a synthetic execution callback. It simulates a lost result delivery: two reads recover the same acknowledged job after **one submit, one callback and one claim**. In a second isolated scenario the terminal write is lost: the slot reports `recovery_required` after the lease window and read-only polling starts nothing. The harness bans WebAssembly instances; this is evidence about routing and ambiguous completion, not a LightGBM guest result. Run `node test_recovery_route.mjs PINNED_WORKER_SOURCE PRIVATE_PREPARED` to repeat only this no-guest fault test.

## Observed project fit and fresh model reload

The public CC0 Palmer Penguins project exercised the normal `runner_dataset_put → runner_project_run → runner_result` route on unchanged LightGBM 4.6.0 WASI. The worker and object store were local simulations, but **both compute jobs used actual WASI**. This is not a live L1 deployment.

| Fit inputs and result | Recorded evidence |
| --- | --- |
| Binary classification | 256 train rows, 12 prediction rows, including five original missing-feature rows; ten NaN-branch visits |
| Regression | 273 train rows, nine prediction rows |
| Both saved models | Three trees each; exact ASCII text files of 1,958 and 1,681 bytes |
| Fit | 930.304 ms; 71,137,090 / 130,000,000 fuel |
| Fresh predict-only reload | 716.512 ms; 68,777,038 / 100,000,000 fuel |

The fresh guest did **not** train either model. All **21 binary64 predictions and 63 leaf IDs** matched the fit guest exactly. An independent tree-text oracle checked both objectives and the real missing branches. See [fit terminal](fit/terminal.json), [reload terminal](reload/terminal.json), [independent parity](reload/independent-tree-check.json) and [release verification](verification.json).

Each job was submitted once. After its acknowledged ID was durably bound, the first result delivery was discarded deliberately; read-only retrieval returned the exact same result, with one claim, one guest and one terminal per job. The separate synthetic stop-loss audit above confirms that no terminal is treated as success or replayed. A host-only CLI argument bug found during reload preparation is recorded in the [reload start](project-reload-20261216T0224Z-start.json); it executed no guest and did not change the pinned WASM, model bytes or limits.
