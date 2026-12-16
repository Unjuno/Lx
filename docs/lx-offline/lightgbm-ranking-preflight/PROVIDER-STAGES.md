# Journaled LightGBM provider reconstruction

The pinned 31-provider manifest is unchanged. It is split into four independent stages, with 8/8/8/7 objects in original consumer order. No real stage was started by the tests below.

## Coordinator protocol

Only after an explicit allocation and after checking the authenticated remote ledger, write and read back an immutable per-stage START. Never start a stage that already has an unconsumed START or a known terminal. The new local directory is exclusively opened and refuses repeats; **after losing a cloud mount, its absence is not evidence that the old code stopped**. An unknown remote terminal or a lost/stale START is a barrier, not a retry trigger.

The approval is canonical JSON with keys `series`, `manifest`, `stage`, `start`, `previous`, `expires`, `state`. The authenticated coordinator supplies and verifies its digest and passes it to the local launcher; the launcher does not pretend to verify GitHub commits on its own. Use a distinct `lightgbm-providers-...` series, the fixed manifest digest, UTC expiration within 720 seconds, and state `approved` only after verified allocation. Stage 0 `previous` is empty. For every other stage place each already verified prior receipt and durable bundle in the evidence directory as `stage-NN.json` and `stage-NN.zip`. Each bound previous record must have keys `state= released`, `stage`, `start`, `remote_terminal`, `terminal_sha256`, `bundle_sha256`, `receipt_sha256`. Prior stages must belong to the same series and manifest. Unknown, duplicate, incomplete or altered predecessor releases fail closed.

After approval, a coordinator may run exactly one:

```sh
LX_LIGHTGBM_PROVIDER_STAGE_GO=yes python3 -B launch-provider-stage.py \
  MANIFEST APPROVAL LIGHTGBM_SDIST WASI_SDK_ARCHIVE VERIFIED_SDK PREDECESSORS \
  FRESH_STAGE_PARENT APPROVAL_SHA256 STAGE
```

The stage preflights exact archive metadata, output scratch and RAM, full SDK extraction, exact provider inputs and predecessor bundles. It launches only the stage's ordered commands and preserves their historical CWD, argv and no-default-config compiler flags. At most 65 seconds per unit, 150 seconds per stage or remaining approval time; stop on first known failure. The start and each exact historical object digest are recorded and fsynced. A stage success requires every object and a digest-verified checkpoint ZIP. A compiler exit with a missing, changed or wrong object is failure. Transport loss cannot produce success or reopen that stage.

Before advancing, transfer `providers.zip` through authorized private durable storage and verify byte readback, preserving the exact local terminal, checkpoint JSON, plus the public digest-only authenticated release record. Do not put object blobs or private storage IDs on GitHub. Restore future inputs via the pinned manifest and released checkpoint validator; the final Python linking recipe still requires all 31 exact historical object hashes, regardless of checkpoint provenance. Link, its static ABI/metering, and guest execution are separately authorized.

## Observed validation

The real official SDK archive and all 31 provider source/argv pins were verified by `test-provider-stage.py`. A complete existing SDK extraction was validated byte-for-byte: 17,195 files, 79 symlinks, 972 directories. Only synthetic relocatable stand-ins were used for stage completion and restore. Fault tests rejected incomplete stage, wrong bytes, mutation of a completed object, observed error, lost executor with no terminal, attempted replay, expired approval, incomplete/uncertain predecessors, incompatible plan and truncated prior checkpoint. No compiler, linker, WASI guest, private upload, or deployed modification ran.
