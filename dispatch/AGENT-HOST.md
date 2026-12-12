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
3. For PNG, read the artifact identified in the terminal receipt and verify byte length, SHA-256 and PNG dimensions. PNG readback passed; use of a PNG as the next job's registered input is a separate test.
4. If a receipt is missing or uncertain, query the original site without dispatching. Do not mark downstream work ready. These steps are a manual client workflow, not automatic scheduling or durable host-failure recovery.
