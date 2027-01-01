# SDK34 raw Wasm metadata and physical map attribution — source only

This generic source checkpoint contains two standalone pure helpers and a fabricated in-memory fixture. It is inert documentation; it does not run a linker, open a real module, read executable or data bodies, or execute a Wasm guest.

Source grammar is tied to the public stock LLVM SDK34 commit `895aa2c896ada719451be2e3673c83da8ddf1141`, especially `lld/wasm/OutputSections.cpp`, `OutputSections.h`, `MapFile.cpp`, `WriterUtils.cpp`, `Writer.cpp` and `llvm/lib/BinaryFormat/Wasm.cpp`.

To run the pure synthetic test locally in Node, from this directory:

```sh
node --input-type=module -e 'import {runSyntheticMetadataSelftest} from "./sdk34-raw-map-physical-source.mjs"; console.log(runSyntheticMetadataSelftest())'
```

The read-at metadata parser skips CODE bodies, DATA payload bytes, and custom payloads. It is not a complete Wasm validator: actual raw linked bytes must be exact, valid, independently pinned stock output from the same run as the map. The map parser attributes physical chunk extents against those verified sections. Archive member selection is not liveness, virtual BSS is not physical DATA, aliases are not counted again, and positive owner coverage alone is insufficient: require zero unattributed DATA payload bytes. Do not claim semantic equality, link success, scientific verification, or physical fit from the synthetic sample. A real caller must separately bind SDK/LLD identity, map and raw output, exact owner mapping, read-at limits and actual attempted-read accounting.
