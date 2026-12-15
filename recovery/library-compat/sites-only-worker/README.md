# Sites-only Worker overlay (offline)

Apply **last**, after the [queue hold](../QUEUE-HOLD.md) overlay on the frozen
v68 restore or on the named-output candidate. The historical recovery chain is
unchanged. This is not a deployment or a migration of stored data.

The generated Worker removes the external Python queue, claim, and finish
operations. The general `runner_submit` accepts only numeric expressions and
bounded `l1-script`; use `runner_submit_site_wasi` for Python in L1. In-Site
Python, the separate NumPy profile, projects, dependencies, data and workspace
tools stay available. It does not remove the Site's internal CPython helper.

A historical external job can still be looked up by its original
`runner_request_receipt`, `runner_status` and `runner_result`. Existing result
retention still applies; an expired result is not permission to rerun. The
overlay never manufactures a stop observation, terminal result or attempt ID.
An active external job is held (`retired_external_python`), not converted to a
Site job. Unknown payloads and mismatched runtime identities are held as well.
There is **no** new-build path for completing external work. Reconcile old
work on the original build before cutover; never bulk-clear a slot or resend
an ambiguous request.

## Reproduction

From the repository root, use Node 24, Python 3, Bash, Git and trusted, separately
verified inputs. No network or Site access is needed. The two source digests in
`prepare.mjs` pin only the known queue-held runner variants, **not** the rest of
the package. Do not execute an unreviewed input tree. The source-only CI step
checks shell syntax for the build entrypoint and reconstructs both retired
runner variants from tracked source. It checks that the preparatory copy does
not retain the old entrypoint or overwrite its inputs. It uses no packaged
WASI or downloads:

```sh
p=recovery/library-compat
s="$p/sites-only-worker"
bash -n "$s/build.sh"
node "$s/test.mjs"
```

Use fresh, private output directories outside the inputs. The offline build
copies each Worker, omits the old entrypoint, rebuilds, stamps and validates it.
Keep the outputs private; never commit a restored Site or its configuration.

```sh
set -eu
bash "$s/build.sh" "$HELD_V68" "$WORK/sites-v68"
bash "$s/build.sh" "$HELD_NAMED" "$WORK/sites-named"
node "$s/test.mjs" "$WORK/sites-v68" "$WORK/sites-named"
node "$p/verify_queue_hold.mjs" "$WORK/sites-v68" "$WORK/sites-named" "$V68" "$NAMED"
```

These tests use in-memory storage, actual numeric and script evaluation and a
**synthetic** Site guest. They verify dropped RPCs, old result and receipt
readback, no writes or new dispatch for held work, build mismatch and
no duplicate starts. With the named variant they also check two input ranges,
four output names and five readback chunks across a receipt lookup. They are
not WASI, remote storage, authentication, or live tests.
Run actual scientific jobs and full named-output readback separately.

## Before a cutover

Use `node "$s/gate.mjs" < PRIVATE_EVIDENCE.json` in a trusted offline
environment. Exit 3 is a refusal. Exit 0 means **input consistent only**. No
credentials, job content or identifiers are printed. Keep evidence out of Git.
Use synthetic fixtures or independently authorized local evidence only.
Keep the live `PROBE_LOG` ledger owner-private: never export production records
just to feed this checker. If the evidence cannot be checked inside the
authorized boundary, leave deployment blocked.
Use the following fields from authorized, independently verified sources:

- `expected_build`: exact currently operating source build, not the proposed one.
- `status`: fresh owner-only `/api/lx/ops/v1/status` snapshot (age 0–60 s).
- `ledger`: actual private `research-runner/v1/state.json` snapshot, not the
  dashboard export. Require a null active slot, terminal recent jobs matching
  their recorded metadata, and unique retained request identities. An empty
  dashboard alone cannot establish any of this.
- `backup_verified`, `backup_etag`, `current_etag`: require a verified,
  restorable backup and the same ledger object generation after the freeze.
- `admissions_paused`, `unresolved_admissions`: affirmative independent evidence
  of an admission fence and zero unresolved requests, including submissions
  with lost acknowledgments. Missing evidence fails closed.

This consistency check does not create or prove a fence, read live storage,
verify a backup by itself, or perform deployment. Hold the fence through the
switch. Re-check the live identity and ledger generation immediately before any
write. Confirm storage compatibility in **both** directions, including archive
and named-output visibility; old v68 alone is not a safe general rollback for
new data. If any condition is unknown, do not deploy.
