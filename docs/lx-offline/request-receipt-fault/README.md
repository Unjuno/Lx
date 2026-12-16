# No-replay recovery after a lost project acknowledgment

Keep the original request ID, expected request fingerprint, project ID and model
SHA-256 before submitting. When the acknowledgment is lost, use the read-only
`runner_request_receipt` with the original ID and expected fingerprint, then
`runner_result` on the recovered ID. Never infer that resubmission is safe from
absence, mismatch, expiry or an unresolved job. The client here does not expose
a dispatch, submit or continue operation; it requires matching successful
stop receipts and matching job, attempt, project and model identity.

## Reproduce the local fault test

Use public source at `3ea3a9a28598abf16653ea36ab29c8fdc9fbc7d3`. Copy
`recovery/v61/source/*.mjs` to a clean `worker` directory and apply
`recovery/v62/receipt.patch` from inside that directory with `patch -p1`.
The patch Git blob is `f0eb7ab681055476132ca6c9fd5cd51455845ca1`;
the original research-runner blob is `e2ffc24ca33fcfd93d7601d1593001f92969c34c`
and the patched research-runner SHA-256 is
`bd7e9955136f6410ece4f513dbce803fa1cc140bff0b71fff509c9828e9c270b`.
Run `node test-request-receipt.mjs` in the worker directory for the published
handler's missing, invalid, mismatch, queued, terminal and retention test.
The related published compatibility probe is
`recovery/replica/check-ledger-compat.mjs` (blob
`e9482201a7884977f735d27a7615f3b65e38a438`).

From this fault-test directory, place the contents of
[the QuTiP project profile](../qutip-project-entry/) in a sibling
`../project-entry` directory. There run
`python build_project.py model-open.json open.zip qutip-open > open.json`.
Back in this directory, run `node fault-test.mjs /absolute/path/to/worker`.

The normal project submit commits its job; a test transport drops the response.
The real patched receipt handler recovers that job. The test explicitly
continues its known queued job **once**, using a deterministic stub for the
executor, not a WASI guest. Recovery then obtains two equal results without
changing the local storage map. Missing, fingerprint-mismatched,
project-mismatched, unresolved and attempt-mismatched replies are rejected.
No runtime, worker, manifest or Sites changes are part of this PR; the copied
worker is patched only for local reproduction. This is not hosted proof.
