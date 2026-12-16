# Read-only receipt recovery client for normal LX projects

Use the same client for scientific domains: it checks the original request ID,
expected request fingerprint, project and optional dependency ZIP SHA-256,
entry module, argv, expected runtime build, exact launch-source SHA-256, WASI ABI,
and current project runner limits. Supply expectations from your trusted original
request and runtime configuration, not from the response being checked. A build
label (especially local-development) is not an attestation of binary bytes.

Call `recoverOriginal(read, expected)` from `client.mjs`. The callback is
`async (name,args) => decoded LX JSON`; only runner_request_receipt and
runner_result are used. Required expected fields:
request_id, expected_fingerprint, project_id, entry_module, argv,
runtime_build, source_sha256. Supply dependency_id when applicable.

- Missing or mismatched acknowledgment: refuse; absence cannot authorize retry.
- Original job queued: return original job ID but do not dispatch.
- Unknown stop: hold slot; do not continue, resubmit or create a replacement.
- Result no longer retained: stop without retry.
- Success: require matching project and runtime provenance and matching
  receipt/result attempt with confirmed stop. No state changes.

## Reproduce the deterministic offline test

Follow [the base receipt fault test](../request-receipt-fault/) to prepare the
worker and immutable sibling project-entry fixture. Use the public v62
receipt patch Git blob f0eb7ab681055476132ca6c9fd5cd51455845ca1, applied to
v61 worker blob e2ffc24ca33fcfd93d7601d1593001f92969c34c. The patched
research-runner SHA-256 is bd7e9955136f6410ece4f513dbce803fa1cc140bff0b71fff509c9828e9c270b.
From this directory: `node runtime-test.mjs /absolute/path/to/worker`.

One deterministic synthetic claim, no real guest. Two read-only recoveries
leave storage unchanged. Negative checks cover missing receipt, fingerprint,
project, unknown stop, attempt identity, runtime build, source SHA, argv,
dependency ZIP and retention. The transport tests simulate selected adverse
responses explicitly. The actual copied, patched worker handles submit,
receipt, claim and result in the positive path. Not a hosted release:
no deployed worker, runtime, manifest or Sites edits.
