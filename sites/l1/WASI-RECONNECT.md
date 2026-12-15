# L1: reconnect across a rollback (offline)

This is a local test of four **exact** staged Worker distributions, not a deployment.
The Python guests use the pinned metered WASM and ZIP. Node replaces the Worker
module bindings and supplies a private, in-memory object store. Each phase runs in
a new process; the parent serializes the store and client checkpoint between them.
MCP reads call the Worker's fetch method directly. No hosted MCP connection, R2,
live account, external runner, user data or paid resource is used.

## Reproduce

Use Node 24 (observed 24.24.0) and the complete offline build directory produced
by `sites/l1/stage.py build`, including `recovered-v68/recovered/{v43,v56}`.
Run from the checkout, with `STAGE` set to that directory:

```sh
node sites/l1/verify_wasi_reconnect.mjs --preflight "$STAGE"
node sites/l1/verify_wasi_reconnect.mjs "$STAGE" > reconnect.jsonl
node sites/l1/verify_wasi_reconnect.mjs --check-log reconnect.jsonl
```

To check the saved record alone without launching any guest:

```sh
node sites/l1/verify_wasi_reconnect.mjs --check-log sites/l1/wasi-reconnect.jsonl
```

Preflight checks the four runtime digests, stamped entry hashes and three
archive assets against the sibling stage.lock.json. The report checker validates
the recorded outcomes, not the provenance of arbitrary reports. The included
record comes from the original offline harness, packaged here with CLI and
stronger result assertions; local paths, process IDs and generated attempt IDs
were removed. Timings, fuel, object digests and state digests need not repeat.
The first invocation in a process includes loading the runtime in its timing.

## What passed

**16 phases, 27 real WASI invocations, no mocked guest results.** Two on v68
(`a8db995f`: UTF-8 text and a 68-byte PNG), one maximum-size named-output job
on `final-named` (`321c07b2`, 41,292,813 fuel in this run), and 24 ordinary
jobs on that candidate to fill the hot window. The other 13 phases started
no guest, attempted no store writes and scheduled no background work.

- Four different 262,144-byte files, each written in two calls. Six complete
  reads of 128 distinct 8,192-byte chunks matched byte-for-byte. A separate
  interrupted read resumed at 524,288 bytes after crossing both v68 variants,
  rechecking the cached half and reading only the missing half. SHA-256 of
  red + green + blue + gray:
  `84dfe34619f5e1098e1dbbbece5e5f21fa873bcbb99180a32345b671958cf611`.
- The current read path verified all 262,144 bytes even for a one-byte request.
  Altering the last byte in an isolated copy rejected a read of the first.
  Full readback drained 32 MiB for 1 MiB returned in this store. This is not a
  measurement of billed traffic or a claim of R2 performance.
- Before eviction both v68 builds (`a8db995f`, `1fa20a92`) preserved the old
  text and PNG and exposed hot result metadata. Neither served named bytes.
  After eviction both reported `result_not_retained` on the named job.
  The bytes were still present; `held-named` (`dd865775`) and `final-named`
  recovered the same archived output and terminal identity without rerunning it.
  Use receipt/result/output reads, not continue, for evicted jobs.
- The two older jobs did **not** request archival retention. After 24 newer
  jobs their result endpoints returned `result_not_retained` and PNG retrieval
  returned `unknown_job` on all four builds. Their terminal records and original
  PNG object were unchanged in this test store. This does not promise indefinite
  storage or access on a hosted Site.

The v68 variants are **not** compatible readers for retained named output.
A rollout must separately provide an appropriate rollback reader and hosted
evidence. This test is independent of the six-case named-output verifier;
do not merge their counts.

`held-named` (`dd865775`) is a historical read comparator **only**. It retains
external submission/claim/finish routes and must never be enabled as a fallback.
It is not the Sites-only recovery reader.
