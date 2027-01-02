# JAX static PJRT C capsule: CPython 3.15.2 WASIp1 source checkpoint

This inert source-only checkpoint preserves the actual selected C capsule adapter and startup declaration. It is adjacent to, not a replacement for, [the existing JAX/XLA source-only overlays](../jax-xla-static-wasip1-source/README.md). There is no workflow, deployment, prebuilt extension, dynamic loader, substituted PJRT table or simulated scientific result here.

## Public upstream identity and source material

- Stock XLA commit [df971129bd82e381954da0185b534220e21798a4](https://github.com/openxla/xla/tree/df971129bd82e381954da0185b534220e21798a4).
- Exact unmodified [`xla/pjrt/c/pjrt_c_api.h`](https://github.com/openxla/xla/blob/df971129bd82e381954da0185b534220e21798a4/xla/pjrt/c/pjrt_c_api.h): 98,048 bytes, SHA-256 `b3d82a2a1b52dab0eb5024c2e807ed66f361001683195c90a69781a2533bfe73`, Git blob `85fcd6511dd174f3082a4cc1403ba894564f7b30`, PJRT API 0.67. Obtain this public source from that exact upstream revision and verify both the byte count and digest before use; do not substitute a different API header or vendor a second copy.
- Genuine stock [CPython 3.15 source](https://github.com/python/cpython/tree/5e58eaad7c58df58dfa8ea549c87996e01dd1077) and actual CPython 3.15.2 WASIp1 target-generated headers from the selected configure, not host Python headers.
- Genuine [WASI SDK 34](https://github.com/WebAssembly/wasi-sdk/tree/5a0bf653a1a06e1c18867567c5937006d3394a69) clang and target sysroot.

The upstream XLA header is Apache License 2.0; retain its stock notices. Reuse the [exact existing Apache 2.0 text](../jax-xla-static-wasip1-source/LICENSE-APACHE-2.0.txt) and existing source-overlay notices. The two adapter files are original recovery source; no third-party binary, copied upstream header, additional license grant or change in repository-wide rights is introduced by this checkpoint.

| Added source file | Bytes | SHA-256 |
| --- | ---: | --- |
| `same67-p1-cp315-capsule.c` | 2376 | `9bf209d7495ee68b7bb6093f867080294bb29ed940a15c5172751dd279b10b3c` |
| `same67-p1-cp315-startup.h` | 480 | `ffac1a90eb0a490c9f3e965d103c8574d8219b13695f63b4b3f7ae9752e73414` |

## Selected standalone object build (reproducibility recipe)

Use a fresh owned source root with an authenticated exact stock header at `xla/pjrt/c/pjrt_c_api.h` and the above two adapter bodies under `xla/pjrt/plugin/lx_static_reference/`. The following parameters stand for the admitted SDK, generated target configuration include directory, stock CPython source include directory, exact source root and a fresh output directory. They are not fixed machine paths or claims of admission. Rejoin all actual input bodies, target ABI and tool identity before running. Stop on mismatch, not a host-ABI fallback.

Macro role: run the selected stock SDK clang and check `__wasm32__=1`, `__wasi__=1`, `__wasip1__=1`, `__SIZEOF_POINTER__=4` and `__BYTE_ORDER__=__ORDER_LITTLE_ENDIAN__`.

```sh
"$SDK/bin/clang" --target=wasm32-wasip1 --sysroot="$SDK/share/wasi-sysroot" -dM -E -x c - </dev/null
```

Then use the selected compile flags (path-parameterized) for the genuine adapter object, retaining the actual dependency report:

```sh
"$SDK/bin/clang" --target=wasm32-wasip1 \
  --sysroot="$SDK/share/wasi-sysroot" -std=c11 -O2 \
  -fvisibility=hidden -ffunction-sections -fdata-sections \
  -Werror=implicit-function-declaration \
  -DLX_STATIC_WASIP1_REFERENCE_INTERPRETER \
  -I"$CP_TARGET_CONFIG" -I"$CP_SOURCE_INCLUDE" -I"$SOURCE_ROOT" \
  -MD -MF "$OUT/capsule.d" \
  -c "$SOURCE_ROOT/xla/pjrt/plugin/lx_static_reference/same67-p1-cp315-capsule.c" \
  -o "$OUT/capsule.o"
```

The source requires the selected WASIp1 reference target and CPython 3.15.2, with the target configuration include directory ahead of the stock headers. Inspect actual dependencies, target type, function bodies and symbol definitions. Normal stock CPython and genuine native XLA interfaces remain separate dependencies; do not invent missing functions, tables or permissive imports.

## Evidence boundary

The selected stock macro and C compilation actually completed successfully. Physical native object verification observed strong `PyInit__lx_static_pjrt` and `LxRegisterStaticP1PjrtBeforePythonInitialize` definitions, both with wasm signature `[] -> i32`. The genuine `GetLxStableHloP1PjrtApi` API provider and CPython API references remained unresolved at this object boundary. No generated object, target header, dependency report, private receipt or built digest is included here.

The C capsule calls the real linked PJRT API provider, requires version 0.67, the expected table size and the named function pointers, and exposes `pjrt_c_api` only when these checks succeed. The separate startup hook must actually run once before any Python initialization and fail closed. The compiled C adapter does **not** prove that its provider exists in the final guest, that the startup hook executes, that `jaxlib` imports, or that a real JAX operation or gradient runs. The full stock provider closure, exact native link, final same-guest scientific workload and capacity fit remain unverified. This is an inert reproducibility checkpoint, not runtime or formal acceptance.
