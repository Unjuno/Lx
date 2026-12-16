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

## Verified on offline public WASI

[One recorded run](public-v38-validation/terminal.json) submitted the six-case
example through the repository's `/mcp` worker: `runner_dataset_put`,
`runner_project_run`, then two identical read-only `runner_result` calls on
the same job and attempt. The worker used simulated object storage and the
actual pinned public WASI runtime in a single instance. It did not use a hosted
Site, a host SciPy substitute, a separate workspace-file route, or a replay.

| Measurement | Result |
| --- | --- |
| Independently bounded cases | 6/6, public WASI CPython 3.15.2 / SciPy 1.18.1 |
| Largest log-mass absolute / series relative error bounds | 3.44e−10 / 4.57e−10 |
| Guest completion | 3.002 s locally, exit 0, no stderr or trap |
| Fuel / configured memory cap | 339,981,069 of 650,000,000 / 96 MiB (not peak) |
| Result | 1,026 stdout bytes; SHA-256 `70dca9d77c0b2279af975982b017ea11ec0c9c5c972c7a4e89c2972587f76ca2` |

The numerical output is identical to the previous
[workspace-file guest](../parameterized-integration/public-v38-validation/terminal.json)
after removing the additional input digest. The project route uses 790,387
more fuel (+0.233%) in this example. These results do not establish performance
for other inputs or the presence of this overlay on a deployed Site.

The [previous host-path checks](offline-route-proof.json) remain separate.
They measured host SciPy 1.17.0, rejected altered requests and receipts, and
used synthetic saved responses in the unit test.

## Reproduce the offline WASI project acceptance

This check exercises the actual repository `POST /mcp` handler, project queue,
read-only project mount, and result retrieval. The worker runs in Node against a
simulated object store, not on hosted Sites. Its `runtime_build` identifies this
test's pinned worker sources and runtime inputs, not any deployed revision.

Recover `ode.wasm`, `loader.mjs` plus its adjacent `shim`, and the uncompressed
`integration.zip` with the [cold public recovery](../scipy-tanhsinh-nsum/README.md#cold-recovery-of-the-verified-public-profile).
On Node v24.24.0, with those files in `$work` as in that recipe:

```sh
tool=docs/lx-offline/integration-project/project_tool.py
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
fixture=docs/lx-offline/parameterized-integration/example.json
python3 -IB "$tool" prepare "$fixture" "$work/prepared" \
  --request-id public-v38-project-integration-once \
  --runtime-build "$(node "$gate" --runtime-build)"
node "$gate" "$work/runtime/ode.wasm" "$work/integration.zip" \
  "$work/runtime/loader.mjs" "$work/prepared"
```

This command ends at [preflight](public-v38-validation/preflight.json), with no
guest or submission. For a separately approved execution, first establish a new
one-attempt ledger and record a durable start commit. Pass that commit SHA as
the final gate argument. Apply an outer timeout (45 s with 2 s termination
grace). If the terminal cannot be recovered, the outcome is unknown; never
replay that attempt. The worker's own receipt is saved and recovered by job ID
before the independently bounded oracle runs.

To certify the saved result again without launching another guest, use the
prepared directory above and the checked-in receipt:

```sh
receipt=docs/lx-offline/integration-project/public-v38-validation/terminal.json
jq .accepted "$receipt" > "$work/saved-accepted.json"
jq .result "$receipt" > "$work/saved-result.json"
python3 -IB "$tool" certify "$work/prepared" "$work/saved-accepted.json" "$work/saved-result.json"
```
