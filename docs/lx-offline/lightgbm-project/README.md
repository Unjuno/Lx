# Data-only LightGBM through a normal LX project

Change only the tables in [example-workload.json](example-workload.json). This packages those data with two reviewed Python source files. Set the ordered feature names and a target column. For each table, the header must match the declared order. Binary features can be JSON `null`, which stays missing rather than becoming zero; regression cells and all labels must be present. Both classes must occur in binary training.

1. Confirm the runtime build and availability of the [bounded WASI LightGBM binding](../../../sites/l1/examples/lightgbm-python-binary-booster/README.md). Do not assume it is in the deployed LX runtime.
2. `python3 -IB project_tool.py prepare workload.json PRIVATE_PREPARED --request-id UNIQUE_STABLE_ID --runtime-build VERIFIED_BUILD_SHA256`. Pass the staged arguments once to `runner_dataset_put`, then `runner_project_run`. Save its structured accepted reply and retrieve the original job with `runner_result`. If the reply is lost, resolve the existing request/receipt; do not resubmit an uncertain job.
3. `python3 -IB project_tool.py certify PRIVATE_PREPARED accepted.json result.json PRIVATE_CERTIFICATE` checks original job, runtime, project, input, stop and output provenance before exporting predictions and exact approved model text. Keep these directories private.
4. `python3 -IB project_tool.py reload-request workload.json PRIVATE_CERTIFICATE > reload.json` prepares a new data-only prediction request. Use `prepare --from-fit PRIVATE_CERTIFICATE` and a new ID. You may replace the prediction rows, not the fit provenance, model digest or feature order.

One or two serial CPU LightGBM binary/regression jobs per project. 32 KiB of input JSON; 4–1,024 train and 1–128 prediction rows, 1–32 features and the same native model bounds. Some combinations of models and rows exceed the bounded response: use smaller trees or fewer rows. It rejects rather than truncates. No dependencies, caller code, extra data mounts, or production changes.

The pinned [project preflight](project-preflight.json) exercises the real repository worker in process with simulated storage. It admitted the unchanged WASM and readonly project loader, with zero guest starts. Current entry evidence is source, schema and preflight only; not a hosted or complete fit result.
