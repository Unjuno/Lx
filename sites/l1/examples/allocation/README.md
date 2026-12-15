# Allocation of capacity, with an independent verifier

Synthetic benchmark, tested on owner-only LX v70. There are 8 requests and 6 capacity pools. Each eligible route has a fixed unit cost. This is an integer min-cost flow, not a general LP solver or an external backend.

1. Register the exact [capacity](capacity.csv) (44 B; SHA-256 `85ddadd24b516e439de85e0662499bf6afc8be89f7a886279ab7e07170ba06bb`) and [jobs](jobs.csv) (167 B; `7c891cc3681f2b02c1bdf6fc0e0e3b85cd4b0c828e911862914d4af1f6230547`). Submit [allocate.py](allocate.py) with two named `inputs.datasets` entries `capacity` and `jobs`, offset 0, exact lengths and hashes. Declare `inputs.outputs` names `plan` and `certificate`, each max 4,096 B, and use `retain_result:true`.
2. Wait for proved terminal success and check both manifests. LX produced a [165 B plan](expected-plan.csv) (`6ea7269abd1f01faf68f0c6b356d790523366186903a6bbe17e1c51f991ab437`) and a [478 B certificate](expected-certificate.json) (`f31a822a500bfb20e157d42680fffcfaeaa73492bfc28db14aa32c53b9b294ac`).
3. Submit [verify_allocation.py](verify_allocation.py) with the original two input IDs and the actual output dataset IDs returned by the first job, named `plan` and `certificate`. Do not upload substitute bytes, rerun the original calculation, or replay a request if its stop is uncertain.

Both jobs used the same live v70 build. Recovered the original receipts without execution. The verifier confirmed 32 allocated units, cost **49**, and nonnegative reduced cost for all 65 residual arcs, without rerunning the optimization. Independent host assignment also found 49. [Local negative tests](test_offline.py) rejected artifacts that had been altered, as well as a feasible but more expensive plan with hashes recomputed. Local tests are not hosted production tests.

## Reuse on another authorized LX workspace

Use the exact owner-authorized MCP URL (ending in `/mcp`) and the full runtime
SHA-256 from that workspace's `runner_capabilities`. The smoke evidence above
applies to v70, not an unverified workspace. This example doesn't grant access
or send anything on your behalf.

1. Store the two CSVs in that workspace with `runner_dataset_put`, using
   `{"base64":"<exact file bytes in base64>","expected_sha256":"<documented SHA>"}`.
   Verify the returned `dataset_id` and byte length; the ID equals the content
   SHA, but copying IDs from another workspace does not create objects there.
2. Choose a fresh unique workflow ID once for a deliberately new run. Persist
   the spec, journal and reserved request arguments locally. Reuse that same
   spec and journal during recovery; do not regenerate the ID, change origin or
   build, or run a second copy from a new journal. The existing planner derives
   two different, deterministic request IDs from the pinned spec and stage.

```bash
# LX_ORIGIN and LX_BUILD must already identify the verified target.
python3 sites/l1/examples/allocation/make_workflow.py \
  --workflow-id "$WORKFLOW_ID" --origin "$LX_ORIGIN" --build "$LX_BUILD" \
  > allocation.workflow.json
python3 dispatch/workflow_journal.py allocation.workflow.json allocation.sqlite reserve
```

The journal is local and sends nothing. For a newly reserved stage only, use the
emitted `tool` and `arguments` on the authenticated pinned workspace. Keep raw
MCP responses private. Read the original receipt with
`runner_request_receipt({"request_id":"<reserved id>"})`; add
`expected_fingerprint` only if you already have a trusted server fingerprint
for that original request. A workflow digest is not a server request
fingerprint. Use `runner_result({"job_id":"<receipt job id>"})` to obtain the matching
terminal result. The receipt and result are separate objects; save the inner
tool response objects, not an MCP wrapper:

```bash
# Repeat with STAGE=allocate, then verify, and corresponding actual results.
python3 dispatch/workflow_journal.py allocation.workflow.json allocation.sqlite \
  receipt "$STAGE" "$LX_ORIGIN" receipt.json
python3 dispatch/workflow_journal.py allocation.workflow.json allocation.sqlite \
  result "$STAGE" "$LX_ORIGIN" result.json
```

Require same-origin server receipt/result IDs, matching request fingerprint,
issuing runtime/source, input and output manifests, `state:"succeeded"`,
`stop_observed:true`, exit 0 and no output truncation. For A, use
`runner_output_read` for each named stream at offset 0 and the actual documented
length. Before recording A's result and permitting B, recompute the SHA-256 of
both full decoded blobs and compare with the fixture's expected length, SHA and
returned `dataset_id`. B's reservation automatically references the original
two CSV datasets and both returned dataset IDs. Compare B's actual verdict
against cost 49, units 32, `optimal:true`, and all 65 residual arcs with
minimum reduced cost 0. Transient errors, mismatch, expired/missing receipt,
retention loss, or an unobserved stop block B; recover only by read-only lookup.
In particular, `receipt_not_found` is not permission to submit a new job.

This run uses 2+4 named read-only ranges and 2 required named outputs whose caps
are 4,096 bytes each. Site maxima are 4 ranges at 256 KiB/range, 1 MiB total;
4 outputs at 256 KiB/output, 1 MiB total; 8 KiB/read; 16 KiB UTF-8 source,
96 MiB guest linear memory, 650M fuel and one active guest per Site. These
are ceilings, not reasons to combine slots or expect another workspace to
match this v70 result. Check its capabilities before dispatch.
