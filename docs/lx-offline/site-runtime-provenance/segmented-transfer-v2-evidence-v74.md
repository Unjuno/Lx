# v74 segmented-transfer evidence and original-case frontier

## Scope

The existing owner-only Site was updated in place. The source overlay in this directory is a reproducible source transformation, not a Site deployment tool. It changes the segmented transfer maximum from 1 MiB to 2 MiB and the matching capability declaration, retaining 64 KiB blocks, exact per-block and whole SHA-256 checks, immutable completion and range readback. A separate synthetic fixture exercised the old-bound rejection, new-bound acceptance, prior-session continuation, corruption/conflict rejection and readback. The v74 deployment and old saved-transfer / same-ID result continuity were observed separately.

## Owner-reported actual evidence

| Material or original case | Observed result | Scope |
| --- | --- | --- |
| Engineering Control material | Complete, independently byte-verified dependency ZIPs | Not a scientific PASS |
| Base Optuna material | Complete, independently byte-verified dependency ZIPs and 1,345,891-byte directory; 21 contiguous readback ranges | Not a scientific PASS |
| Engineering Dask material | Complete, independently byte-verified dependency ZIPs and 1,953,254-byte directory; 30 contiguous readback ranges | Not a scientific PASS |
| `engineering/control` | Actual v74 execution ended with `unsupported_or_invalid_program`; same terminal independently read back | No numeric result, stdout, stderr, exit or fuel outcome exposed |
| `base/optuna` | Actual v74 execution ended with the same generic error; same terminal independently read back | No numeric result, stdout, stderr, exit or fuel outcome exposed |
| `engineering/dask` | Actual v74 execution ended with the same generic error; same terminal independently read back | No numeric result, stdout, stderr, exit or fuel outcome exposed |

These three actual terminal failures are not numeric assertion failures, and matching classifications do not establish a shared cause. The verified material restoration removes the previously measured missing-material blocker, but does not prove runtime usability. No unchanged failed-case replay is claimed.

## Formal count

The six v73 updated-compatible original-case admissions remain **6/38**, with historical owner-reported **4/38** separate. Old v74 continuity checks did not re-execute all six original cases on v74. No new formal admission is claimed for the three failed v74 executions. Strict legacy-version parity and cold archive-only retrieval remain unproven. The public versioned recipe, repository CI and owner-only execution evidence are separate forms of verification.
