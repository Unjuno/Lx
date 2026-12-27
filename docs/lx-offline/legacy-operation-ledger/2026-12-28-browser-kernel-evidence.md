# LX legacy fixed-case evidence — 2026-12-28

This record separates genuine local WebAssembly execution from a live Site
deployment, a physical hosted/browser execution, and retained result retrieval.
It does not amend the formal legacy operation ledger or its success numerator.
The existing owner-private Site is still the target; no new Site, public
artifact exposure, unrestricted native capability, Linux-only substitution, or
CI workflow change is implied.

## L20: science-plus/zarr

Reference: legacy commit `eb36f74e482edd41fbb5911754a28160037a12a3`,
`recovery/linux-cpu/verify_science_plus.py`, original Zarr case (line 20).
Original fixed science creates a 3×4 int32 local store, values 0 to 11, 2×2
chunks, then reopens the array read-only. The new local host separately observes
file-handle close and fresh-descriptor reopen; the original Python fixture does
not explicitly close the writer. Expected sum: 66; four edge padding values: zero.

A new fixed browser-worker-compatible V8 host path was exercised locally in
Node 24.24.0. Prior independently reviewed bytes were reused, rather than
retuning or replacing the scientific operation.

| Material | Measured identity |
|---|---|
| CPython WASI module | 49,103,494 B; SHA-256 `41c051c5dc7f59ca2251d91488d895b326b33781665504cbda1b922cf334ab87` |
| Exact immutable data pack | 37,275,969 B; SHA-256 `2c2e3199785a6803dbf9734be2e819918a39814944f7142d6d7c5e3b52da0179` |
| Canonical raw index | 494,555 B; SHA-256 `3ff18e702f1516968c49d24f1c5015c71f5cea6338ca8b4462dec7f5c46e3ef3` |

- Input tree: 2,684 files, 277 directories, 47 zero-byte files; 12
  module parts and 9 data parts, each at most 4 MiB. Whole and part digests,
  exact individual copied read-only inodes and canonical index checked.
- One local guest start, rc=0, actual linear memory 41,943,040 B; 42 imported
  WASI functions; 6,054 host calls, 797 opens, 0 denials, one scoped writable
  localstore mount and protected mounts stable.
- Observed five output files (metadata 631 B; chunks 25, 25, 21, 21 B),
  stdout 39 B, stderr 257 B and answer 6 B all matched the old independent
  artifact pins. An independent reader decoded four actual Zstd chunks into
  twelve int32 values 0–11 (sum 66) with four zero padding positions and
  checked close/fresh-descriptor reopen/positive read evidence for all five.
- New-local prepare 1.308 s, guest 1.796 s; sampled process RSS 226,942,976 B
  (not a measured peak, guest memory or tablet guarantee). This is a local
  V8 fixed-worker result, not an observed live browser run.
- Local route tests used mock storage: authorization denial, one conditional
  claim, one terminal save, same-ID retrieval, replay/tamper rejection.
  The immutable browser observation SHA-256 was
  `330a8ee6c8772aa336b8bed1a2f5811ca0fff23962fa76dfad6bf52c36a62f85`.

The new owner-private Site package includes an additive fixed L20 route and
fixed-only transfer UI, with the existing native protection intact. An
independent actual-old-artifact comparison found 109 of 110 old regular
files byte-identical, with only the old worker changed by an additive L20
route/dispatch and runtime-build stamp and two new files. Actual native
package: 112 regular files, 64,563,200 raw tar bytes (<64 MiB), 18,576,442
compressed bytes. Source and private publication completed; independent
native readback confirmed the owner-only audience and same old main runtime
archive. One already mature Meshio named output (955 B) also read back exactly
after the Site update, without another guest start. This targeted check is
not a claim that every earlier case was rerun.

The transfer UI's local mock tests verify fixed complete/part hashes,
same-ID resume, no automatic replay of an unacknowledged interval, monotonic
confirmed offsets, and status-only handling of an uncertain ordinary finish.
A known native handoff does not issue a competing browser finish. The
preflight read-only asset status disables guest start before both materials
are staged. No physical L20 Site dataset transfer, live original guest
execution, durable L20 result, or formal L20 pass was observed in this record.
Browser-submitted output equality is not server execution attestation.

## L98: engineering/statsmodels

Reference: the same legacy public commit,
`recovery/linux-cpu/verify_engineering.py` line 98; fixed original source
364 B, SHA-256
`abe1d4a34baddf43fbba2ae7dd95a6f42b47935c7acf68d502b759944a18506d`.
Original `statsmodels.api.OLS` and `add_constant` on x=0…5, y=1+2x.
Expected coefficients (1,2) and R²=1 with tolerance 1e-12.

Exact pre-existing Wasm 114,395,463 B, SHA-256
`4f04fd5f9cc55995dc63390d5a2272380b1e26099f13e1e29e41f6642d5ccd07`;
statsmodels 0.14.5 donor profile; 6,057 material bodies, no modern ABI mix.
The first distinct local V8 fixed host attempt was held, rc=1 because the
existing genuine optional pandas mmap guard had not been enabled. It produced
no scientific output; no formal pass. The measured correction was to activate
only the four historical fixed donor profile options, with no mmap stub and
no alteration of original science, module or dataset.

Corrected independent local Node 24.24.0 V8 fixed read-only host:
- One new start, rc=0, stdout 140 B, stderr 0, 56 B metric exactly matching
  the prior independently preserved metric; SHA-256
  `223e8bc17fe2127489bf5f577375b7e98c4de5d5a8ac910fb6a6d64b6c6d72c1`.
- Observed coefficients [0.9999999999999991, 2.0], R²=1;
  independent rational OLS max error 8.88178×10⁻¹⁶.
- Actual linear memory 84,344,832 B (<96 MiB), 16,289 host calls, 2,115
  path opens, 43 typed WASI imports, no denials, no writable preopens.
  Guest 6.378 s, total 8.666 s; sampled Node RSS 610,836,480 B (not guest peak
  or tablet/browser device proof).
- Fixed case CAS and receipt tests are local mock-only, not hosted evidence.

This is a distinct actual local original-case success with a non-author
mathematical check, not a repeat of a prior Wasmtime calculation. L98's live
Site transfer limit, browser execution, durable LX result and formal pass are
not established here.

## L16: base/hdf5

Reference: same legacy commit, `recovery/linux-cpu/verify_linux_cpu.py`,
line 16. Exact original fixed Python fixture 284 B, SHA-256
`093f944bb96a165609ef947414bbf715cdef7bd59ca4cc7a63aa43d6337d0436`.
The native donor's actual stock registry contains 59 modules, including the
24 genuine registered h5py extension entries and the retained pure modules.

A new fixed original h5py local V8 guest executed once, rc=0, stderr 0,
stdout 39 B. Measured prepare 0.629 s, guest 1.109 s, 40 MiB actual linear
memory; 2,508 calls, 324 path opens, no denials. True create, reopen, close
and unlink observed. The artifact was 4,049 B, SHA-256
`ac48c22986f6a8e7dfa218eade8b10fa834c353160fc6f926d748dce4e8b1ecc`,
byte-identical to the prior oracle image.

A non-execution-author independently read the actual artifact using native
HDF5 C, not the producing h5py interface: rank 2, 3×4 signed int32, 3×4
chunks, gzip level 4, all twelve values 0–11 and sum 66, all five handles
closed rc=0, SHA unchanged. This proves the fixed original local science
under the old CPython donor profile, not a fresh ABI port or a new formal Site
pass. No live L16 guest or durable L16 Site result was established.

## Evaluation boundary

The local evidence above may guide a fixed owner-only browser or hosted path,
but must not be counted as a new formal Site result until the original case is
actually executed in the agreed live environment, the result is durably saved
and an independent reader verifies the scientific result. An uploaded asset,
compiled module, CI result, synthetic fixture, or mock receipt is not that
evidence. Existing successful Site results should be read back by their
original identifiers rather than replayed solely for reporting.
