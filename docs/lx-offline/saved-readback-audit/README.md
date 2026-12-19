# Audit one saved LX Project result pair

The checker consumes an **already recorded**, independently trusted caller
transcript. It never contacts LX, writes to the Site, starts a job, reconstructs
a lost request, or downloads any result. It checks one observed Project
submission and two reads of the same completed job and attempt. This is
separate from validating the numerical result, the running deployment, or the
archive API implementation.

```sh
python3 -IB docs/lx-offline/saved-readback-audit/check_saved_readback.py capture.json
python3 -IB docs/lx-offline/saved-readback-audit/test_check_saved_readback.py -v
```

## Capture contract

Use an independently verified, original request plan for `expected`. Do not
derive its expected fingerprint or build from the result being checked. Keep
the full **decoded tool arguments and results** and the original distinct
caller trace identifiers during the submission and readback window. Exclude
credentials, auth headers and unrelated calls.

The file is an object with `schema: "lx.saved-readback-capture/v1"`, an
`expected` object and a `calls` array in recorded order. Expected identity:
`request_id`, `request_fingerprint`, `project_id`, `runtime_build`,
`entry_module`, and `output`. Use `{"kind":"stdout"}` for #178 or the Dask
stdout case, or `{"kind":"named","name":"integral-result"}` for #187. When
the output contains the mounted input digest, pass the independently known
`input_sha256` as well. Do not supply it for fixed sources whose output
does not carry that field.

A call row has `call_id`, `method`, `arguments`, and `response`. Start
with the one `runner_project_run`, opting in to `inputs.retain_result` as
approved. Its response is the recorded acknowledgement, or JSON `null`
if it was lost. With a lost acknowledgement, record
`runner_request_receipt` under the original request ID and expected
fingerprint **before** reading the job. No resubmission or manual continuation
is allowed in this capture. Read-only `runner_status` calls for the original
job may be included if needed.

Record exactly two `runner_result` calls. For a named output, follow each
with that read's `runner_output_read` ranges, covering the original bytes
in order. The checker compares UTF-8 stdout bytes without reserializing
them. It checks each named range, its association with the attempt, and the
complete named digest before comparing both saved copies. Any wrong
identity, nonterminal or truncated result, missing range, or changed bytes
rejects the capture. The output on success is a small consistency report
with bytes and SHA-256; it does not print the raw result.

## Evidence boundary

A supplied transcript is not authenticated by this program. Distinct trace
identifiers and one observed submit in the file do not guarantee independent
requests or completeness of an untrusted trace. The reported retention
declaration does not distinguish a hot stored result from an archive-only
read, prove real expiry-period preservation, or authorize any Site operation.
Only the authorized observer can join the report to official tool provenance
and the separately verified deployment and storage binding.

The existing [#178 v59 execution](../legacy-numpy-scipy-pandas/README.md),
[#187 local recovery](../../../sites/l1/examples/sympy-rational-integral/README.md)
and [Dask local result](../legacy-dask-sync/README.md) remain valid in
their respective scopes. Their saved summaries are not automatically
full two-call captures or hosted evidence. Use the existing independent
scientific checker on the exact result bytes, not on the consistency report.
The supplied tests use synthetic tool replies and start no guests.
