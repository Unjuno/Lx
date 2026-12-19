# Archive-only LX result readback (owner dispatcher adapter)

Ordinary `runner_result` may read a recent result from the hot ledger. Reading
it twice, or seeing a retention opt-in in its manifest, does not show that it
came from the retained archive. This adapter adds `runner_archived_result`.
It asks only the existing validated retained archive reader for the original
job and labels success `read_source: "retained_archive"`. It does not start,
continue or write a job or decipher unknown receipts. It deliberately never
falls back to a hot result. Pre-existing tools and calls are left as-is.

## Wire it to the already-authorized Site

1. Stage this module inside the exact owner-only LX source checkout. Mount
   it **after the existing owner authorization**, at the same tools dispatcher
   as the normal result tool. This adapter is not a web endpoint/authorization
   middleware and must never be wired to a public endpoint.
2. Supply `attachArchivedResult({tools, callTool, readArchivedTerminal})`;
   use the returned tools and dispatcher only inside the already authenticated
   scope. `readArchivedTerminal(jobId, context)` must select the current
   Site's *dedicated existing* integrity-checked retained archive lookup by
   the supplied job ID. It must not call the ordinary result tool nor build
   keys from caller-provided bucket names. Map the verified archived terminal
   to `{job_id, attempt_id, runtime_build, state, execution_stop_observed,
   result}` from the archived record, using the existing safe owner
   projection for `result`. Return null only if archive is absent; surface
   other backend failures as exceptions, without disclosing their contents.
3. Check wiring on the exact staged Site source, including owner-only behavior,
   actual archive reader/integrity and binding selection, compatibility with
   existing results, and no change to the active release during staging, ACL or retention. Do not mount
   it if the private source exposes only a shared hot-first result reader.
   The public historical restoration series is **not** the active v71 source.
   No configuration, archive data or private Site code is included here.
4. After the separate release and case approvals, call the new read-only tool
   for an original stopped, retained job ID. If known, use the expected
   original attempt and execution build. Compare the complete result with an
   independently captured second result by those identities and independently
   check the scientific output. An archive miss/mismatch/error is a blocker,
   never a request to resubmit. Named output range evidence (e.g. VTU) must
   still attest where its actual bytes came from; this terminal proof alone
   does not certify named ranges.

## Local verification

```sh
node --test sites/l1/support/archive-readback/archive-readback.test.mjs
```

A controlled fake dispatcher verifies archive selection, repeated reads of the
original attempt, missing/corrupt/mismatched terminals and ordinary-tool
compatibility. No network, secret, guest or live archive is used. The PR check
runs only these Node tests, with read-only repository permissions.

This is executable adapter code, not a Site deployment or a claim about
existing v71 artifact identity, R2 or #178's production execution. The real
wiring and owner authorization are separate acceptance gates.
