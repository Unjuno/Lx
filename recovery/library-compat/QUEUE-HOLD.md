# Preserve queued jobs across a build change (local only)

This optional overlay is separate from the frozen v68 restore. It can be applied
to a disposable copy of the v68 baseline or a named-output candidate. It does not
deploy, transfer data, clear receipts, authorize promotion, or modify the
original pinned recovery files.

A queued job with a manifest pinned to another runtime stays queued. Its
status, result, original request receipt, duplicate submit and continue calls
report `recovery_reason: "pinned_runtime_unavailable"`, `slot_held: true`,
`safe_to_retry: false`, `automatically_replayed: false`. There is no new
attempt, terminal result, slot release or background dispatch. The request
fingerprint check, idempotency conflict, and busy response for a different
request remain in force. Do not submit a new ID or automatically retry.
After an operator restores the exact, known-safe owning build, the original
queued job can be explicitly continued by its existing job ID. This rule
does not authorize retrying an unconfirmed running job.

## Source-only CI

Run `node recovery/library-compat/test_queue_hold_source.mjs` with Node 20+
and Git. The check reconstructs the v68 runner modules from local recovery
files in a temporary directory, verifies the original runner source hash,
applies the overlay and tests synthetic source identities. It uses mock
storage and a counting guest, not a stamped package, WASI or a live Site.

## Reproduction

Use Node 24, Git and the existing recovery toolchain. Let `BASE` point to a
validated local v68 restore, `NAMED` to a different, already validated
named-output build, and `WORK` to a new empty scratch directory. Run from
the repository root. Both input directories must be trusted offline Workers.

```sh
set -eu
p=recovery/library-compat
cp -a "$BASE" "$WORK/held-v68"
cp -a "$NAMED" "$WORK/held-named"
bash "$p/build-queue-hold-candidate.sh" "$WORK/held-v68"
bash "$p/build-queue-hold-candidate.sh" "$WORK/held-named"
node "$p/verify_queue_hold.mjs" "$WORK/held-v68" "$WORK/held-named" "$BASE" "$NAMED"
# The verifier currently uses inline cases and emits JSONL on stdout.
node --expose-gc "$p/verify_named_outputs.mjs" "$WORK/held-named" "$WORK/cases.json" \
  > "$WORK/verification-queue-hold-named.jsonl"
```

The first two arguments to the hold test must be differently stamped patched
Workers. Additional arguments are original builds used as **queue owners only**.
The test verifies both patched directions and every extra owner against each
patched receiver. It recomputes the package digest, uses the bundled Worker
with a memory bucket and a counting guest stub, and checks byte-identical
ledger preservation. The named-output test separately uses actual local WASI.
For a negative control, passing the two unpatched originals as the first two
arguments fails on `runner_continue`: the receiving build would mark the
queued job failed.

This is not an admission fence or a backup. An unmodified old build is **not**
a safe fallback for newer queued work, archived results or named outputs.
Before deployment, confirm a recoverable backup, a quiescent queue, no
unresolved admissions, preservation of historical data and readable results
in both directions. Local checks do not establish any of these production
conditions.
