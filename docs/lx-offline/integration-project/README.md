# Run a data-only model through the standard LX project entry

This adapter packages a caller's **JSON data** with two fixed, SHA-256-pinned Python modules. The [`runner_project_run`](../../../project-bundle.mjs) transport still needs a project ZIP, but callers neither write nor upload arbitrary code. Change only the [workload JSON](../parameterized-integration/example.json). The accepted four-case integration fixture and the parameterized WASI acceptance remain independent of this adapter.

## 1. Prepare without contacting LX

From the repository root, confirm the target runtime's recorded identity first. Use the authorized, read-only `runner_capabilities` response to compare its `runtime_build` with the build you intend to use. A matching capability label alone does not establish that the `tanhsinh/nsum` overlay is installed. If the target lacks the required runtime or its identity is uncertain, stop; this helper does not alter or update a Site.

```sh
tool=docs/lx-offline/integration-project/project_tool.py
python3 -IB "$tool" prepare my-workload.json new-private-bundle \
  --request-id YOUR_UNIQUE_KEEP_IT_STABLE_ID --runtime-build EXPECTED_RUNTIME_BUILD_SHA256
```

The new directory contains the deterministic `project.zip`, its input/build manifest, and JSON arguments for `runner_dataset_put` and `runner_project_run`. It contains a base64 copy of the private input: keep it local and do not commit it to Git or share it.

## 2. Submit once using the ordinary project tools

1. Call `runner_dataset_put` with `dataset-put.args.json`. Its returned `dataset_id` must equal the manifest's `project_id`; identical uploads reuse the same immutable bytes.
2. Call `runner_project_run` with `project-run.args.json`. Save the authenticated submit response's **structured JSON** locally as `accepted.json`. Keep its job ID and the original request ID; do not use retry as a discovery method.
3. Recover the result **read-only** with `runner_result` on that job ID and save the terminal's structured JSON as `result.json`. If the initial submit reply is lost, use `runner_request_receipt` with the original request ID when that read-only tool is available; then recover the original job's execution manifest. If the job identity cannot be verified or the stop was not observed, do not resubmit or certify the result.

## 3. Independently certify the recovered output

```sh
python3 -IB "$tool" certify new-private-bundle accepted.json result.json
```

The checker rebuilds the exact project from its validated input and source pins. It compares job and request fingerprints, project/entry and runtime identity, execution limits, an observed successful stop, and the input SHA echoed in the same stdout. It also enforces the parameterized assay's independent model-specific bounds. A failed/unknown job, mismatched build, changed input, extra dependency mount, or bad numerical bound does not produce a certificate. These checks bind the saved copies to the trusted response you obtained; they are not a signature on manually edited screenshots or JSON.

## Verification and limits

The exact repository project queue and result path were tested against simulated storage with one host callback, no second launch on repeat readback, and a conflict for an altered submit under the same request ID. The normal project entry executed the six-case example on host SciPy 1.17.0; all six host bounds passed. The protocol comparison rejected changed job, runtime build, fingerprint, input digest, and unobserved stop. [The unit test](test_project_tool.py) uses explicitly synthetic saved receipts:

```sh
python3 -IB docs/lx-offline/integration-project/test_project_tool.py
```

This is an offline transport and host-oracle result. It is not an LX guest, proof of a deployed Site build, or a promise this adapter has passed hosted runtime admission. The shipped code, project entry wrapper, and data are fixed or verified separately from the original fixture.
