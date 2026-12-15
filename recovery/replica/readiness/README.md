# L1 private ledger observation (offline reference only)

This is an unregistered function and a synthetic test. It does not read a
live Site, add a route/tool, modify existing Workers or grant permission to
deploy, thaw, restore or submit a job.

`observeL1Ledger(scope, expected, source)` checks **one pinned read** of the
fixed LX state key. Before a future caller uses it, the caller, not this
function, must authenticate the owner and verify the exact L1 Site, saved
deployment, executable build, project and physical R2 binding. The binding
label alone is not resource identity. Pass a read-only adapter scoped to
that verified binding. The expected scope and immutable object
`version`/`etag`/`sha256`/length must come from independent trusted
evidence, not the same unchecked read, a public request, session header,
job page, or guessed environment. If any identity cannot be established,
this operation is not available. The supplied test uses fake identities.

- Identity mismatch, absent object, failed read, missing body, insufficient
  proof, malformed bytes, incompatible JSON shape or unresolved active
  entry returns `{state:"hold",reason:<fixed enum>,drain_verified:false}`.
- A well-formed complete object with explicit `active:null` returns
  `{state:"observed",reason:"ok",drain_verified:false}`. It does not say
  `idle` or `ready`. A running object's lease deadline does not prove its
  producer stopped. Expired leases are held too. No IDs, counts, origin,
  metadata, payload, result, auth detail or exception is returned.
- The bounded stream check consumes one read, validates opaque object
  version, ETag, size and SHA-256, and only then parses UTF-8. The parser
  requires the existing writer's `JSON.stringify` encoding, explicit
  active/past/requests, and consistent known receipts. Different or future
  encoding is unconfirmed rather than normalized. The 2 MiB cap is a
  conservative bound for this reference check, not an observed R2 limit.
- This does not verify terminal/transfer references, historical completeness,
  provenance of the pins, host access restrictions, writers' current
  state or a sealed checkpoint. In particular it cannot prove a global
  drain or rule out a concurrent write. Confirm admission closure and
  ACKs for all outstanding writers independently before any future
  inventory, and prohibit reopening on missing/stale authority.

```sh
node --test recovery/replica/readiness/test_observe_l1_ledger.mjs
```

The tests use a fixed in-memory Get-only adapter with no guest and synthetic
positive/negative controls. They perform no filesystem reads other than the
local test/module and no network or environment access.
