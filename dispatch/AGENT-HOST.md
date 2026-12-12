# LX agent execution host: L1 acceptance checklist

LX runs a Python script submitted by an agent on L1's CPU and returns a result the same or a successor agent can verify. Develop and verify L1 only; replicas reuse its verified build, not separate implementations. No UI or alternate provider is required.

## Working surface

| Capability | Evidence and boundary |
|---|---|
| Code in, terminal result out | Owner-only MCP accepts Python source; existing L1 jobs returned terminal states and verified stdout. This is a bounded WASI runtime, not an unrestricted shell. |
| Immutable input | [1 MiB segmented upload and readback](https://github.com/Unjuno/Lx/blob/f3a6912282c296705345e4df585589ea0d6dcb83/README.md) verified end to end. Interrupted client recovery, larger authenticated binary payloads and host loss must be tested separately. |
| Small outputs | A PNG can be read out. A [176-byte NPY round-trip](https://github.com/Unjuno/Lx/commit/03736fa7f93ce2456d252ae7a1f34c054f57e94a) was verified by a second job using client-side restoration. General file export and automatic handoff are not established. |

Live build checked: `a8db995fed08c4f0b9e81fa763e44b929080354c929ce404053160c78712caaf`. That build advertises a single active job, 16,384-byte source, 96 MiB guest memory, and no guest network, shell or runtime pip. Observed fuel ceiling is 650 million; stdio ceilings are 4,000/2,000 bytes. Treat these as release-specific, not guarantees for other builds.

## Acceptance tasks

1. **P0: agent round trip.** A delegated agent submits a deterministic fixture through L1 MCP, then reads back terminal success and full output; independently verify its digest and matching runtime build. A root-only submission does not pass this criterion.
2. **P0: recover without dispatch.** A second authorized agent uses only the original request ID to resolve the job and read the same terminal result. A missing receipt does not imply that another submission is safe.
3. **P0: observe concurrent admission.** Only count the test when a distinct request reaches L1 while the first is observably nonterminal. Verify the second is explicitly busy with no new job, and the first result is unchanged. If overlap was not observed, record no result. Do not replay a request with unknown admission.
4. **P1: verifiable handoff.** Use a stable result reference and digest. Reject truncated, mismatched or nonterminal output before passing it to the next job. Keep arbitrary binary output, large input, retention and host failure as separate acceptance cases.

See [dispatch workflow](FLEET.md). Do not widen access or copy the build to another site based only on the checklist.

## Passing an output to another job

1. Read the terminal result for the pinned job and check receipt identity, including runtime build and input/code digests. Require observed stop, success with exit code zero, no termination reason, and complete stdout/stderr byte counts with no truncation. For fleet jobs set `require_complete_text: true`; a text check alone does not verify receipt identity.
2. For a small numeric array, use [export_array.py](export_array.py) with the verified fleet receipt. Verify the raw-array digest and separately record the resulting NPY file hash and length. Register the file as immutable input on the same owner-only site. Pass its fixed dataset ID and exact range. In the consumer verify file hash, shape, dtype and array bytes; load NPY without pickle. This path is limited to 1–2 dimensions of little-endian i4/i8/f4/f8, with raw payload no more than 1,800 bytes.
3. For PNG, read the artifact identified in the terminal receipt and verify byte length, SHA-256 and PNG dimensions. PNG readback and re-input of one small synthetic fixture passed; see evidence below.
4. If a receipt is missing or uncertain, query the original site without dispatching. Do not mark downstream work ready. These steps are a manual client workflow, not automatic scheduling or durable host-failure recovery.

## L1 acceptance evidence: agent-to-agent retrieval (2026-12-13 JST)

A delegated agent submitted one 226-byte Python script through owner-only MCP. The submitting agent retrieved its own complete terminal result. A different authorized agent separately recovered the job using only the original request ID, then retrieved the same terminal result without dispatching or resending. The orchestrator independently hashed the exact submitted 226-byte source, including its final LF, and matched the execution manifest. The orchestrator independently read both records, compared job and attempt identity and request fingerprint, and recomputed the fixture from `32 + (i*i + 17*i + 11) % 95` for `i=0..511`.

- Runtime: site-wasi-python 3.15.2, exact build above. Source digest: `f5dc47b72092e1666bca2dd747088f029ff045c7118e9c61496d102bf73d092d`.
- Result: 512 bytes, sum 39,949, SHA-256 `be025e3e594f74232b3cd7b5979031e6e115d5c336bc0cec9d2508f6b825ff6e`.
- Terminal state succeeded; stop observed; exit 0; no termination or stream truncation; captured and total lengths matched at 102 bytes on stdout and 0 on stderr. Fuel used: 41,790,854.
- Confirms same-owner read-only handoff. Does not establish independent tenant access, owner permission separation, long-term retention, simultaneous admission, host failure recovery or parallel execution.

## L1 acceptance evidence: observed single-slot contention (2026-12-13 JST)

Two different harmless WASI requests were submitted once each through owner-only MCP, near-simultaneously, with no artificial delay or inflated workload. Both used the same L1 build.

- A was accepted as queued and later stopped successfully. Its stdout `A 2861214720` matched the independent sum-of-squares formula for 0 through 2047. The receipt reported no stdout truncation.
- B returned `busy` with `active_state: running` and the active job ID equal to A's. No job ID was issued for B. The subsequent read-only lookup of B's request ID reported `receipt_not_found` with `safe_to_retry: false`. We did not resubmit B.
- The response naming A is the overlap evidence. Receipt absence alone is not permission to retry. This check does not prove fairness, behavior under load or host loss, or long-term retention.

## L1 acceptance evidence: completed request replay (2026-12-13 JST)

For request A above, first recover the retained, stopped, successful receipt using its exact request fingerprint. Then submit the exact same source with the same request ID once. The live response returned `dispatch: not_needed` and preserved job ID, attempt ID, launch-commit timestamp and finish timestamp. No new run was dispatched.

The restored source independently confirms that a retained successful matching request cannot reach launch; a different fingerprint conflicts. A *queued* matching request may dispatch, so a read-only request receipt lookup remains the safe first response to a lost acknowledgment. This test is not permission to retry unknown requests and does not establish retention duration or behavior after host loss.

## L1 acceptance evidence: generated PNG consumed by another job (2026-12-13 JST)

One short WASI job created an 82-byte, 2×2 RGB PNG. The owner-only MCP artifact read returned the actual resource bytes, matching an independent construction byte-for-byte and the producer's terminal receipt. Those same bytes were registered as immutable input with SHA-256 `6a184107ad10cafcbe1da86cab0279a48d1553f84ddb7c6a0ca1143f2c538e0c`.

A different L1 job on the same WASI build read exactly 82 bytes from that immutable dataset, checked the length, signature, all chunk CRCs, dimensions, decompressed scanlines and whole SHA-256, then returned a complete successful receipt. Producer and consumer both reported stopped, exit 0 and no truncated streams. This is a verified client handoff for an opt-in PNG, not generic file export, an automated DAG, or a large-file test.

## Read-only verification for an agent handoff

1. Call `runner_request_receipt` with the original request ID (and its known fingerprint, if available). Only if the receipt is successful and stop is observed, read `runner_result` with the receipt's job ID. No submission is needed.
2. Call `complete_wasi_handoff(receipt, reply, request_id=..., expected_build=...)` in [verify_text_result.py](verify_text_result.py). The caller must supply the trusted request ID and pinned L1 WASI build. Pass `expected_source_sha256` and/or `expected_fingerprint` independently when available. The helper links receipt/result and checks terminal completion and both full streams. It does not authenticate the source of a reply; use the owner-only connector.
3. Missing, pending, mismatched, or truncated results do not go downstream. Do not turn validation failure into a submit.

The helper passed the 15 existing stream cases, 23 handoff cases, and one receipt/result fixture derived from the live L1 handoff with identifiers replaced, all executed in one L1 WASI job. Repeat the synthetic cases with `python -c 'from dispatch.verify_text_result import cases,handoff_cases; print(cases(),handoff_cases())'`.
