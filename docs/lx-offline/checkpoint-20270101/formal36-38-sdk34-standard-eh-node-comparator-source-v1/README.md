# Standalone standard WebAssembly EH diagnostic: SDK 34 and stock Node

This inert source-only checkpoint preserves two independently authored, generic minimal native test source files and a reproducibility note. It does not include a Node harness, deployed service runner or import policy, private environment data, scientific fixture, compiled object/module, generated receipt, output digest, or workflow. This is an implementation diagnostic, not a scientific computation or deployment, and is not evidence of production runtime compatibility.

## Provenance and rights

The C++ and C sources are original minimal feature diagnostics, not borrowed examples or a user's scientific fixture. Their bodies are identical to those selected for the prior actual local standard-EH stage. No new license grant or change to the repository's existing rights is asserted. Retain all applicable rights for the separately supplied stock toolchain/runtime; no third-party source or binary is redistributed by these files.

Public primary source references:
- Exact [WASI SDK 34 source](https://github.com/WebAssembly/wasi-sdk/tree/5a0bf653a1a06e1c18867567c5937006d3394a69) and its [C++ exceptions documentation](https://github.com/WebAssembly/wasi-sdk/blob/5a0bf653a1a06e1c18867567c5937006d3394a69/CppExceptions.md), public Git blob `0e8bbce47cc615e2793d369047b05cfa50ec871e`. The documentation specifies the stock flags for standard (non-legacy) Wasm exception instructions and the genuine unwind provider.
- [Node.js v24.24.0 WASI API documentation](https://github.com/nodejs/node/blob/v24.24.0/doc/api/wasi.md), public Git blob `6f477a765daf3a9563d0614984478fdd1f960326`, and the public [WebAssembly core specification](https://webassembly.github.io/spec/core/). The Node WASI documentation does not promise secure sandboxing. Use only independently verified trusted minimal fixture material, not untrusted or arbitrary downloaded Wasm.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `eh-probe.cc` | 1781 | `92fce2120f78a82ef3ddc97053c8e24e8f5d67ba437ba2be72a2fd958a703ada` |
| `eh-helper.c` | 104 | `0f20fc059494c08eeafcc4b401100e397c108a62f16c5d80c590cbf4da541f47` |

## Source-derived stock compile and strict link recipe

Use the genuine SDK 34 compiler, standard WASIp1 target sysroot and genuine unwind provider. Authenticate the current inputs, compiler identity, target and pointer width; use fresh owned bounded output. These are the stock selected command forms with paths parameterized, not an exact historical command receipt or instruction to execute arbitrarily. The C helper is an actual independent C translation unit. The C++ fixture uses actual C++17 typed throw/catch/rethrow and destruction behavior, not fake exception providers.

```sh
"$SDK/bin/clang++" --target=wasm32-wasip1 --sysroot="$SDK/share/wasi-sysroot" \
  -std=c++17 -O2 -fno-lto -fwasm-exceptions -mllvm -wasm-use-legacy-eh=false \
  -c eh-probe.cc -o "$OUT/eh-probe.o"

"$SDK/bin/clang" --target=wasm32-wasip1 --sysroot="$SDK/share/wasi-sysroot" \
  -std=c11 -O2 -fno-lto -c eh-helper.c -o "$OUT/eh-helper.o"

"$SDK/bin/clang++" --target=wasm32-wasip1 --sysroot="$SDK/share/wasi-sysroot" \
  -fno-lto -fwasm-exceptions "$OUT/eh-probe.o" "$OUT/eh-helper.o" \
  -lunwind -Wl,--unresolved-symbols=report-all -Wl,--fatal-warnings \
  -o "$OUT/eh-probe.wasm"
```

Require a genuine strictly resolved module and actual standard EH instructions and typed exception tag/catch shape, not merely an internal tag section or compiler option. Never permit arbitrary unresolved symbols, fake exception functions, invented exit behavior or substitute ABI. Independently rejoin actual compiler/native/linked results; no generated proof accompanies this source checkpoint.

## Reproducibility with the public stock Node API

The previous local harness is not included. To reproduce independently using the published Node/WASI API, inspect and review the actual trusted fixture's imports with `WebAssembly.Module.imports`, accepting only the explicit required standard `wasi_snapshot_preview1` functions. Do not automatically approve arbitrary imports, reuse an unrelated deployed policy, or add a foreign provider. Validate the actual module; use a fresh stock WASI instance for each mode, version `preview1`, an empty environment and no filesystem preopens, and `returnOnExit: true`. Construct the instance using `WASI.getImportObject()`, then call `WASI.start()`. This is a procedure, not a supplied or executed public harness and not an actual security sandbox.

For the normal mode, give the guest just its program name. Require guest return zero and the exact expected source marker `LX_EH_PROBE_GO normal=5 catch=8 destructors=1,3,2`. This exercises ordinary return, typed catch, wrong-catch exclusion, rethrow and genuine RAII destructor order across unwinding.

For the negative mode, give the same program name plus `uncaught`. Require the source marker `LX_EH_PROBE_NEGATIVE_BEGIN` to be flushed before the host observes a genuine escaping `WebAssembly.Exception`. Normal return, a generic trap/error, validation failure or arbitrary nonzero guest exit is not a passing negative. In particular, guest exits 23 and 99 are failures, not exception proof. Preserve actual output/status and exception class in an owned bounded run. The public procedure has not been executed anew as part of this checkpoint.

## Actual evidence boundary

The earlier local SDK34 C/C++ two-object standard-EH strict link and stock Node comparator executed successfully for these original minimal source bodies: the normal typed catch, rethrow, RAII and wrong-catch path passed, and the negative run produced a genuine uncaught WebAssembly.Exception after the source marker. The actual earlier comparator, its admission policy, private evidence and compiled results remain private and are not distributed here. No new comparator implementation or run is provided.

This is only a local stock compiler/Node feature diagnostic for the prior actual stage. The alternate Rust/LLVM20 ThinLTO diagnostic and fuel-metered exception-to-loop backedge test were not executed. No current production metering transform, exception control-flow charging, production runtime compatibility, complete scientific provider closure, same-guest original scientific result, module/package fit, durable retrieval or formal completion follows. Do not infer these from internal tags or standalone correct catch/rethrow.
