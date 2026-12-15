# Verified executable metered KMeans candidate (local only)

**Static acceptance passed**, including V8 validation and actual V8
compilation without instantiating the module. The candidate is
57,189,096 bytes, SHA-256
`0dbcff23143643751e658dc87a10aa9f998667e7c7644a226de20903072a0819`.

- Existing 43 imports, memory section and `memory` / `_start` exports
  remain unchanged. The sole added export is the normal LX fuel global
  `__l1_remaining`. Memory remains initial 640 and maximum 1,536 pages
  (96 MiB). No runtime configuration was changed.
- 53,425 function-entry debits and 96,360 loop debits. Counts match the
  previously executed original-rule streaming WAT transformation for
  the same stripped input. Independent static check confirms all function
  entry call positions, body-size deltas, and exact fuel guard/decrement
  helper bytecode. The same zero-fuel trap and normal runner limit apply.
- The low-memory binary assembly was independently compared with the
  actual accepted v56 metered release:
  `03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652`.
  Its entire Wasm was byte-equal after removing only a redundant five-byte
  Binaryen DataCount section that the original WABT round-trip omits.
  Every executable section was already byte-equal. The candidate input
  contains no DataCount, so no normalization was applied to it.
- The old WABT validation process was killed by the host while opening
  this candidate. The already-assembled bytes were not rebuilt; they
  passed V8's validation and static compilation instead (peak Node
  RSS 154,460 KiB). No Wasm instance was created, and no KMeans candidate
  workload or production operation occurred.

## Reproduce offline

The candidate input is the stripped five-extension relink (SHA-256
`94e4bf9a0bee61247223f275fe922e82684960e23cf5f82fe4b829cf6ed059f6`).
Use a new output path. The binary assembler takes complete original
operator boundaries from the WABT disassembler and does not serialize
a massive text AST.

```sh
python3 -I -B meter-l1-wasm-binary.py "$WABT/wasm-objdump" \
  "$STRIPPED_KMEANS_WASM" kmeans-candidate-metered.wasm
python3 -I -B verify-metered-kmeans-layout.py meter-l1-wasm-binary.py \
  "$STRIPPED_KMEANS_WASM" kmeans-candidate-metered.wasm
node --max-old-space-size=256 --wasm-num-compilation-tasks=1 --liftoff-only \
  verify-kmeans-v8.mjs kmeans-candidate-metered.wasm
```

KMeans fit still requires the release-shaped Python archive and its
verified scoped package imports. Neither library fit nor hosted LX is
qualified by these static results. The image is an isolated executable
candidate, not an optimized deployment artifact.
