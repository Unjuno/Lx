# L1 private checkpoint: design and offline rehearsal

**Not deployed.** Proposed execution uses only the existing owner-only L1
Worker and its bound `PROBE_LOG` R2 storage. No second Site, host, external
database, executor or file export. This is a same-bucket rollback checkpoint,
not independent disaster recovery. It cannot protect against bucket loss.

## Evidence and hard limit

- Available Sites row tools address **D1**, not R2. The Sites Storage guide
  provisions R2 through a Worker binding. No native R2 snapshot/restore CLI
  or global writer-drain barrier was established. Source Git, remix and
  deployment archives do **not** back up R2. Preserving a binding across
  rollback is not the same as reverting its data.
- Restored v68 `worker.mjs:85-108,134-165` admits raw chunk PUT and MCP calls;
  `ops-dashboard.mjs:5-31` filters history and abbreviates or removes IDs.
  `research-runner.mjs:75-94,139-169,421-438` treats missing state as empty,
  can dispatch even on a matching duplicate, and can fail work pinned to
  a different build. Never submit, continue or probe to check for idle.
- `transfer-session.mjs:55-74,146-160,233-279` records uploads separately.
  An idle job slot, expired lease, expired upload or two matching inventories
  cannot prove prior writes have drained. A previous PUT can finish later.
  The mixed-build queue-hold patch is separate, not a lock or backup.

**No cutover without positive drain evidence.** A future instrumented L1
could reserve writer tickets in a separate private admission record within
PROBE_LOG. Admission and closure must compete on that same conditional
write. Every mutating path, including streamed writes and background tasks,
must enroll before dispatch. Close the generation, deny new admissions and
keep each ticket until terminal/storage acknowledgement. Never clear an
unknown ticket on timeout. Prove the same closed generation and zero tickets
**before the first scan** and again before seal. Bound contention and verify
quota; a shared record can serialize requests. Today's v68 does not enroll:
a new Worker cannot retroactively fence its existing invocations. Without
an authoritative drain, the bootstrap remains blocked. No client-provided
identity, ticket count, clock, epoch or attestation can substitute for the
current private control record.

## Before a temporary release

1. Require the owner's defined window covering a writer pause, private
   maintenance version, one same-binding copy and verified reopening on the
   prior version. Exclude added charges, original-data writes, deletion,
   restore, ACL/environment changes, release upgrade and external transfer.
2. Confirm owner-only audience, operator identity, origin, exact project,
   successful deployment ID, saved version, commit, matching rollback archive,
   compatible recovery readback, binding continuity and known prior result
   digests. A source-only version needs a deployable matching archive.
   Preserve `r2: PROBE_LOG` and `capabilities: ["mcp"]`; never set the binding
   to null. Verify runtime separately from source and archive. v68 digest:
   `a8db995fed08c4f0b9e81fa763e44b929080354c929ce404053160c78712caaf`.
3. Verify private deploy/rollback permission, scoped R2 listing, conditional
   creation and checksums. Pin one run, deadline, byte/operation ceilings,
   no-extra-charge headroom and rollback reserve. Refuse unknown limits,
   automatic publication windows or concurrent/ambiguous deployments.
4. Pause every producer. Reconcile admissions, jobs and transfers read-only;
   drain before blocking completion. Keep producers paused through return
   and readback. Never interrupt, retry, claim, finalize or clear work.
5. Only after those gates may a separately reviewed temporary private build
   deny all ordinary dispatch before entry, including MCP duplicates, raw
   uploads, probes and continuations. Verify its identity, original binding,
   ledger presence and prior drain including `waitUntil`. Never initialize
   an absent ledger. Unknowns block copying.

## Proposed operations, not endpoints

The reviewed run fixes all scope and budgets. No caller-provided key, ID,
URL, prefix, cursor, bytes, file or code. Require owner-only access and
server-side operation authorization on the exact origin. Service access
alone does not prove visitor identity. Never write credentials into source.

| Operation | Semantics |
|---|---|
| `inspect()` | Read-only expected identity, ledger, drain, authority and budget checks. |
| `step(expected_seq)` | One bounded page or stream. Require the current nonnegative safe integer. Reserve a unique create-only intent, then commit the verified receipt. |
| `status()` | Aggregate sequence and stage. On ambiguous ACK, read status without replay. |
| `verify()` | Read-only final attestation of completed verification and seal. No unlock. |

Sequence starts at zero and advances only on the verified receipt. Duplicates
can only report prior outcomes. No stale, skipped or ambiguous advancement.
Keep journal, cursors and shards private. Return only
`{phase,seq,objects,bytes,verified,manifest_sha256,reason}`; digest null until
verified seal. Fixed reasons: `ok`, `denied`, `unknown`, `busy`, `changed`,
`incomplete`, `integrity`, `budget`, `expired`, `conflict`. No data, paths,
exceptions or per-object hashes in responses or logs.

## Inventory → copy → readback → rescan → manifest → seal

Only these keys relative to `research-runner/` are inputs. Job and attempt
(`j,a`) are 32 lowercase hex, hash and upload (`h,u`) 64 lowercase hex, and
`n` a bounded canonical decimal offset. Never list the whole bucket.

- `v1/state.json` required; `v1/workspace.json` or proven absence.
- `v1/terminal/{j}/{a}.json`, `v1/artifacts/{j}/{a}/{h}`,
  `v1/archived-result/{j}.json`, `v1/datasets/{h}`.
- `v2/transfers/{u}/state`, `v2/transfers/{u}/parts/{n}/{h}`,
  `v3/dataset-index/{h}.json`.

Exclude diagnostics, runtime archives, secrets and prior snapshots. Follow
opaque cursors until `truncated` is false, not until a short page. Reject
repeats, missing pages, malformed keys, missing required links, unexpected
orphans, active jobs, receiving transfers, unresolved ACKs or source drift.
Check receipt/attempt identity, successes and failures, terminal and archive
consistency, workspace hashes, dataset ranges, dependencies, projects, PNG
and named/binary references. Follow the index's **actual** upload ID, which
can differ on deduplication. Stream contiguous parts, verifying lengths,
part and entire SHA-256. Distinguish known legacy absences (e.g. v68 direct
Python completion in the ledger) from unexplained loss. Cold receipts remain
cold; do not synthesize results or run guests.

Process data solely in private L1 memory and PROBE_LOG. Snapshot objects are
create-only under
`research-runner/maintenance-snapshots/v1/{fixed-run}/`: `START`, journal
pages, content-addressed blobs and ordered manifest shards. Use conditional
creation; read back exact metadata, length and SHA-256. A null write, absent
body or lost ACK is not success. Never overwrite, delete or blindly retry.
Require the same complete source inventory including versions, metadata,
hashes and counts. Recheck the fence. Write and verify `manifest.json` binding
source identity, totals and all shard digests. Write `COMMITTED` **last among
snapshot objects**, pinning the verified manifest digest. No later mutation
of this snapshot is permitted. This marker is a candidate, not authority.

Separately, the same private control key used to close admission must move
from `DRAINED` to `SEALED` by compare-and-swap on its exact prior version.
Bind owner, project, binding, build, closed generation, epoch, run and digest
to this transition. Require the same valid deadline, verified inventory, no
writer tickets and no held operations. Racing hold/expiry transitions must
compete on that key. A failed precondition, lost ACK or ambiguous marker
is not success: keep writers paused, reconcile by readback only, never retry
the transition blindly. A candidate marker alone cannot authorize reads,
promotion or reopening.

## Read-only restore and rollback

Require the current authoritative private `SEALED` record plus the matching
immutable marker and manifest. Verify all shard digests and identities.
Refuse on absence, mismatch, stale authority or ambiguity. Keep the same
authority for the whole verification, reconciling it before release.
Map original scoped keys through the manifest to sealed
blobs, validating size and digest before reading a bounded range. Return
proven absences only. Give the trusted reader only `get` and `head`, never
a client-selected key or fallback to mutable storage. This recovery view
does not replace the original ledger or authorize data rewind.

Unknown deployment means **unknown serving state**, not a confirmed fence.
Keep producers paused and reconcile the existing deployment ID. On success
or safe abort, verify unchanged source and drain. Returning to v68 immediately
reopens writes: require authorized reopening and producer pause. Never
infer reopening permission from a snapshot. If a seal was attempted, require
the reconciled authoritative outcome first; no reopening on ambiguity. Use
`deploy_private_site_version` on the exact previous saved version and same
project, omitting tunnel changes. Verify terminal success, version, owner-only
access, binding, runtime digest, existing receipts/results and removal of
maintenance controls before resuming producers. On any uncertainty keep
the producer pause, preserve evidence and report; no forced rollback.

No canary here. Before later promotion revalidate changes since reopening
and headroom for the 24 hot results, 24-hour expiry and 2,048 request IDs.
v68 alone cannot read newer named/binary/archive results. Require a proven
compatible reader before new-format writes. Never erase post-checkpoint data.

## Offline test

```sh
node --input-type=module -e 'import {checkSyntheticRestoration as run} from "./test_l1_recovery_view.mjs"; console.log(await run())'
```

These fixtures exercise immutable candidate markers and readers only; they
do **not** implement the private authority CAS or attest a live drain.
The Web API test matches two independently pinned `test_l1_checkpoint.py`
synthetic manifests. In all 35 one-writer orderings, 15 admissions precede
closure. Matching scans alone allow 3 stale snapshots; ACK only by seal
still allows 1. Requiring ACK before scan 0 admits 3 and holds 12, with no
stale seal **in this model**. This is not a platform guarantee.

For trusted offline source, call `checkRunnerReadback(researchCall, false)`
for v68 or `checkRunnerReadback(researchCall, true)` for a named-output
reader. It uses fresh relative timestamps for synthetic records, never
a live clock substitution, and rejects dispatch or writes. These development
tests do not install any runtime dependency on L1.
