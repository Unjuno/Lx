# Narrow L1 read-only recovery candidate

Offline only. This wrapper accepts the exact named-output-compatible **Sites-only**
reader build `321c07b20d863b7ec01777e2d6ff5f96a50f9dbea2e9ade90b1ea113d333aa9f`.
The old v68 and the older compatible comparator `dd865775…` are not eligible
rollback builds. This candidate is not a package ready to publish. No Site,
binding, live record, owner access, deployment, or normal submission was changed.

The existing MCP reads stay usable: request receipt, status and result, PNG,
single and named binary outputs, workspace list/read, transfer status/read.
The only HTTP path is POST `/mcp`; discovery, initialization, list and ping are
local metadata, and reports never schedule work. Names are explicitly allowlisted,
independent of read-only annotations. In particular, no raw PUT, compute probe,
new work, pending-work continuation, transfer commit, workspace write or
external Python endpoint can reach the underlying Worker. Its storage facade
only provides scoped get/head and cannot use the original writable environment.

## Inputs that would still require a verified production adapter

`createReadOnlyRecovery({verifiedBaseBuild, expectedLedgerSha256,
expectedManifestSha256, backend, tools, openCheckpoint})`
takes the independently verified packaged Worker's exports and a trusted
adapter. The adapter must open a verified, immutable, same-owner L1 checkpoint
view, validate exact manifest/object version/hash for every exposed object, and
return `{scope:'L1',ledger_sha256,manifest_sha256,manifest_bytes,bucket}`.
Configure both expected digests independently, at construction, from the pinned
original checkpoint. The JSON-RPC caller cannot supply them. The reported
digests and actual bytes must match both pins, and the verified manifest's
`objects` must contain exactly one ledger row
`[stateKey,objectVersion,"application/json",byteLength,sha256]` binding the ledger.
The wrapper retains those exact ledger bytes for the duration of each request.
An invalid ledger, missing manifest or substituted checkpoint is a refusal,
never an idle slot.
It never falls back to the live `PROBE_LOG` binding. No source code, raw
storage objects, or job payload is emitted by diagnostic errors.

Do not plug a mutable bucket into this interface or export the live ledger.
The adapter and the existing owner-only Sites gateway, immutable snapshot,
writer fence, complete recovery evidence and permission remain prerequisites.
Successful reads do not imply the original writers have stopped, that the
snapshot is authorized, or that job admission can resume. Use only the
same approved owner/private data boundary, without a public endpoint or an
alternate Site. The MCP response returns requested private results only after
the outer owner gateway, which local tests do **not** simulate.

## Offline check

From a repository checkout with the pinned local package, run:

```sh
node recovery/replica/read-only-candidate/test.mjs /path/to/final-named
```

The test verifies all 104 package files and executes the exact canonical reader
against fabricated snapshots in memory, with outbound fetch, guest loads and
scheduling trapped. Any temporary or recovered files and actual job records
stay off the shared repository.
