# Checkpointed native build design (no authorization to run)

A4 remains unresolved; see [the unchanged receipt](NATIVE-A4-UNRESOLVED.md). The observed A4 progress did not preserve exact object bytes or terminal evidence; none may be recovered by assumption. This plan does not start, resume, or replay A4. A fresh build series needs independent confirmation of old-work termination and explicit approval; do not run this while A4 is unresolved.

The plan binds the same 425 original files and exactly seven recorded source-stage edits, the same endian/SDK/exception/single-thread flags, probe, and link order. It contains 103 units as 13 sequential stages (12 × 8, then 7); a stage ID and every object-name/source SHA-256 are explicit. The plan only asserts source and command inputs. It does not assert an object hash before compilation.

## Required future execution protocol

1. Recreate the source using the pinned official commit archives and existing source preflight/staging scripts. Verify the normalized entire source tree, TU order, manifest, probe and SDK archive. The canonical JSON emitted by the following command must hash to `827f505ad6620aea37663fd5172e83c4f0364932902badea795bd4b983f062a4`:

   ```sh
   python3 checkpoint-native.py plan source-preflight-checkpoints-v1/source \
       source-closure.json legacy_probe.cc \
       source-preflight-checkpoints-v1/xgboost-cpu-tus.txt
   ```

2. For the separately authorized series, a trusted operator pins each stage START to GitHub and reads it back before running any compiler. The START includes the series, plan SHA, stage, exact ordered unit IDs, compiler and SDK digests, immutable previous terminal (if applicable) and the stated wall/CPU/RAM/disk guards. Stage work is sequential, only the named units, never a guest. Use the source-pinned recipe and expand only `<SDK>` and `<SRC>` from verified roots; do not take compiler switches from input data. Preserve log and object IDs; do not overwrite an earlier directory.
3. Seal only after actually observing successful terminal and reading back every expected object. The canonical compiler success input to the sealing verifier is `{"exit":0,"plan":"<plan SHA>","stage":0,"start":"<immutable remote START commit>","state":"success","units":["000.o",...]}`; a statement cannot replace observed completion. Use `checkpoint-native.py seal` to emit a deterministic, uncompressed ZIP and receipt, rejecting failed or unknown completion. The receipt binds stage and START, exact terminal bytes/digest, bundle bytes/digest, and every object length and digest.
4. Store the bundle in private durable workspace storage and read back its hash and byte count before declaring the stage consumable. Keep only the source recipe and digest/receipt on GitHub, not binaries or private attachment identifiers. Publish and verify an immutable GitHub terminal receipt with status, exact object and bundle hashes and trust-bound START. Keep its trusted receipt digest, terminal digest and private storage locator separate. If the bundle transfer is interrupted, verify readback before proceeding. A successful compiler process with unavailable bytes is not a reusable stage.
5. At resume, look up the existing start/terminal from the trusted remote ledger plus verified private bundle. Run `checkpoint-native.py restore` with expected plan, stage, START, terminal and receipt digests; it checks exact ordered members, SHA-256 and bounded WASM relocatable shape before writing a new directory. An incomplete/missing/unresolved stage is never fed to the linker or silently relaunched. No next-stage start until prior terminal and artifact readback are known.
6. Only after all 13 originally intended stage IDs are accounted for, the independent link gate should require all 103 unique units in order and recheck current object bytes against every accepted receipt. Link under its own bounded START and terminal; then apply the unchanged import/memory and metering checks. This document and verifier do not implement an authorized compiler or linker launch, and do not alter the learner or enable unsupported platform capabilities.

Synthetic seal/restore passed for eight shaped WASM object stand-ins. Negative controls rejected wrong stage, wrong start, wrong terminal, unlinked Wasm, implicit start, unresolved terminal and a corrupt bundle. No native compiler, linker, WASI guest or object upload ran.
