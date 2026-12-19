# Original Linux dense solve + grouped sums on the standard LX project entry

This single fixed synthetic example keeps both numerical operations and
inputs of the `numpy-scipy-pandas` case in the
[pinned Linux CPU verifier](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L12).
It runs genuine SciPy `scipy.linalg.solve` on the same 2×2 dense matrix
and pandas `DataFrame.groupby("k").v.sum()` on the same three rows in one
WASI-compatible project module. The expected solution is [2, 3] and the
integer sums are {"a":3,"b":4}. It does not reproduce the earlier Linux
worker, sandbox checks, package versions, other analyses or the
`lx_emit` storage interface. The same matrix only (without the pandas
groupby) appeared in a historical [v68 L1 benchmark](../../../recovery/performance/l1-v68-reference.json)
under a different request path. That is not today’s hosted proof.

## Prepare and verify locally

`python3 -IB docs/lx-offline/legacy-numpy-scipy-pandas/test_host_entry.py`
runs the exact prepared ZIP entry on native Python with the project mount
emulated, then checks its numerical output with the separate standard-library
Fraction/integer oracle. This requires SciPy, NumPy and pandas already on the
host; it does not install them. It does not start a WASI guest, contact Sites,
demonstrate the deployment or exercise hosted storage.

`project_tool.py prepare example.json ABSENT_DIRECTORY --request-id ID --runtime-build DIGEST`
uses the same pinned project compiler as `../integration-project`.
It writes the deterministic 4,346-byte project ZIP and local JSON arguments.
The underlying pinned input, workload and entry are the same no matter which
request or runtime build ID the authorized operator records. Test IDs and
local runtime stamps must never be used for a hosted attempt. The compiler
does not submit or contact LX.

## Offline archive smoke (GitHub CI)

The PR check uses public, fixed recovery files from the checkout; it does
not deploy a Worker, use a Sites project ID, install Python packages, or
contact a live LX instance. With Node 24, Python 3 and `zstd` already
available, run from the repository root:

```sh
fixture=docs/lx-offline/legacy-numpy-scipy-pandas
scratch=$(mktemp -d)
node "$fixture/archive_smoke.mjs" published-wasi-readback "$scratch/published"
python3 -SIB "$fixture/verify_archive_smoke.py" published-wasi-readback "$scratch/published"
python3 -SIB "$fixture/test_archive_smoke.py" "$scratch/published" -v
python3 -SIB "$fixture/restore_public_v59.py" "$scratch/v59"
node "$fixture/archive_smoke.mjs" public-v59-wasi-run "$scratch/recomputed" "$scratch/v59"
python3 -SIB "$fixture/verify_archive_smoke.py" public-v59-wasi-run "$scratch/recomputed"
```

The first path rechecks the captured v59 stdout and starts no guest.
The second verifies the published guest materials and starts one metered
WASI guest on the unchanged project ZIP. Both save the result to local
disk, open it twice from separate processes through the archive-only
adapter, and check the bytes and numerical result independently. A
missing archive must not fall back to the ordinary result path. Neither
test attests a hosted deployment, job, or archive. Temporary IDs are fixtures.

For a separate native Linux comparison, use `native-run` in both smoke
commands with a new output directory and pre-installed NumPy, SciPy and
pandas. It measures one native run with an emulated project mount. It
does not count as a WASI run.

## Measured evidence and remaining gate

[Local evidence](local-evidence.json) separates three results:

- The exact packaged entry passed on native Python with a simulated mount.
- Neither the compact nor the full public v38 ZIP contains pandas. Admission
  stopped before starting a guest in both cases.
- One metered **public v59 WASI guest**, using the repository project launcher
  and the same fixed ZIP, returned both original calculations. The independent
  oracle confirmed the approximate solution [2, 3] (maximum absolute error
  1e−15) and exact sums {"a":3,"b":4}. The guest returned normally in 2.672 s,
  using 437,136,935 of 650,000,000 fuel, with exit 0, empty stderr and 384 bytes
  of stdout. The evidence pins the WASM, decoded ZIP, loader, entry, input,
  launch source and output hash.

The v59 Python archive digest matches the v71 capability declaration; that
does not attest the live v71 deployment or its loaded artifact. The public
v59 test did not use the hosted Worker, authenticated MCP, receipt recovery,
archival retention or any expiry policy.

## Before a hosted attempt

No upload, submission or deployment is part of this preparation. First
identify the existing owner-only L1 deployment and verify its runtime build,
metered WASM, decoded standard-library ZIP, loader/shim, relevant mounts
and ordinary project/results tooling. An offline fixture digest is not a
deployment digest. Stop if they cannot be matched to evidence or if the
target does not support the chosen contract.

After explicit approval, use one ordinary `runner_dataset_put` and one
`runner_project_run` on that existing L1 only. Use an unused stable
authorized request ID and record the expected request fingerprint from
the exact deployed protocol and submit arguments. If verifying the opt-in
archive of an L1 version that supports it, agree on `inputs.retain_result`
before submitting and include it in the recorded contract, not in the
version-neutral candidate ZIP. That is not a promise to retain older
results across deployments.

Use `runner_result` twice on the original job ID with no replay. Preserve the
same job, attempt, runtime build, project ID, request fingerprint, observed
stop and complete stdout bytes. The numerical certificate is separate from
the retention/attempt evidence. Use the original request ID and expected
fingerprint with the authorized `runner_request_receipt` if the acceptance
reply was lost. Refuse an unknown or identity-mismatched response; it is
not permission to submit a replacement.
