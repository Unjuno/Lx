# Native consumer Wasm prerequisite objects

These source candidates are independent compile-only increments. They do not bundle native providers, SDK files, vendor sources, or object bytes. They do not execute the historical Python API, link a runtime, or certify any science case or Site.

- `xgboost-fixed.c`: genuine fixed C API consumer of the official XGBoost 3.0.2 header; actual relocatable object contains 16 exact native API undefined symbols and four CODE frames. The positive and reversed-label controls are source conditions, not measured predictions.
- `lightgbm-dense-native-closure.{hpp,cc}`: typed direct C API carrier; actual object contains 20 exact typed strong native API undefined symbols and 20 pointer relocations over 80 bytes. No provider, ctypes callback, training or prediction is claimed.
- `pyscf-typed-new.S`: new source derived from the public typed ABI contract, not historical private assembly. Actual object contains 27 strong callable definitions, each with one typed indirect call and exact local forwarding, no callable undefined symbols; no dispatcher or PySCF calculation is claimed.

Additional independently checked prerequisites in the evidence map are the unchanged official Arrow 20.0.0 builder object (three scoped strong typed definitions, no full link) and the stock h5py 3.13.0 API generation with separately pinned HDF5 1.14.6 source custody. Neither distributes upstream source here or asserts a native provider link.

The measured target was `wasm32-wasip1` with official WASI SDK 34.0 / clang 23.1.0. Use the matching upstream headers and explicit target/sysroot, without replacing their interfaces. The C++ direct-reference object used Wasm exception support; the assembly object used the integrated assembler. The current native provider/link and complete scientific original fixture remain separate gates. See `evidence.json` for artifact pins and stage boundaries. Upstream XGBoost and LightGBM retain their respective Apache-2.0 and MIT notices; no vendor source is distributed here.
