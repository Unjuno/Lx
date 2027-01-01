# Native provider compatibility: SDK34 and LZ4 (WASIp1)

This is an **inert source-only recovery checkpoint** for the CPython 3.15 + Polars 1.30.0 intermediate. It records two separately real-compiled, physically ABI-verified provider components. It does not package a Wasm module, deploy a service, trigger CI, change Cargo resolution, or declare the compound Arrow–Polars–DuckDB fixture passed.

Use the preceding [CPython/Polars native recipe](../formal36-CP315-Polars-native-material-source-v1/README.md), [Polars source locks](../formal36-polars130-static-wasip1-source/README.md), and [SDK34 material map](../sdk34-physical-map/README.md). The existing [LZ4 source profile](../../../../sites/l1/gpt-sites-runtime/recipes/polars/lz4-wasip1-profile.json) and [source stager](../../../../sites/l1/gpt-sites-runtime/recipes/polars/stage-lz4-wasip1-profile.py) remain the only LZ4 source-selection profile and stager; they are not copied here.

## 1. Same-version SDK34 libc, standard-page profile

The selected Rust LLVM 20.1.2 Wasm linker uses standard 64 KiB linear-memory pages; the ordinary SDK34 LLVM 23.1.0 linker defines the newer synthetic data address `__wasm_first_page_end`. The original SDK34 libc uses this address in the non-PIC Clang >= 22 branch of its page-size header. The same upstream header already provides the standard fixed 64 KiB fallback. Select that existing fallback only with the private, opt-in `LX_WASI_LLVM20_FIXED_PAGE=1` define, and only for the four measured affected members, when using this exact standard-memory profile. Do not invent a numerical symbol definition, ordinary data allocation, or permissive undefined option. No global SDK header or archive is changed.

The [source lock and argv recipe](source-lock-and-native-provider-recipe.json) pins the SDK34 release asset, source commits/trees, original stock archive and affected member bodies, source selection (184 plus 185 exact regular Git leaves), and the four actual successful compile argument arrays parameterized by local paths. The initial source scope needed the separately selected upstream musl include directory; the final source scope has 369 regular files. The source-derived flags are not a claim about the literal original SDK release build command.

For reproduction, obtain the pinned public source and SDK separately in new directories, verify exact bodies and Git blob identities, then copy the original pinned page-size header into a new private override directory. Dry-run the exact one-line patch on that copy before making the change:

```sh
patch --dry-run --forward "$PAGE_OVERRIDE/__macro_PAGESIZE.h" < wasi-libc-fixed-standard-page.patch
patch --forward "$PAGE_OVERRIDE/__macro_PAGESIZE.h" < wasi-libc-fixed-standard-page.patch
```

Only use the patched header after its exact old/new SHA-256 and reverse transformation are checked. The original source and installed SDK header remain stock. Construct each compiler argv as an argument array by replacing the named path placeholders in the JSON; do not shell-evaluate the JSON. Check the target compiler, actual dependencies, and actual selected private header. The four targets are `sbrk.c.obj`, `getpagesize.c.obj`, `sysconf.c.obj`, and `dlmalloc.c.obj`; do not replace other members.

Copy the exact stock `libc.a` to a new, otherwise empty private overlay directory. Use the SDK's `llvm-ar rcs` with the four new object paths in the JSON. Verify the sequence and every body by member ordinal (there is an unrelated repeated basename), including all 858 unaffected original bodies. Verify complete undefined-symbol output using the genuine SDK `llvm-nm`, and independently compare the physical old/new external Wasm definitions, signatures, symbol flags, aliases and target features. Only the intended synthetic-page undefined reference may be removed from each of these four objects. Keep the stock SDK and the derived archive distinct.

Actual observed component result: four native objects; 13 identical strong callable external definitions and three preserved alias groups, same target-feature records; 862 ordered archive members, 858 unaffected bodies byte-identical, four original affected positions replaced, complete derived archive no unresolved reference to the synthetic page symbol. The derived archive measured 3,245,522 bytes (stock 3,245,870). Another build's path-dependent debug metadata may differ; regenerate the actual ABI and content checks.

## 2. Genuine LZ4 C providers without the shadow allocator headers

The locked `lz4-sys 1.11.1+lz4-1.10.0` crate is the material authority. Use the linked existing profile and stager; do not replace its source lock or add another patch. It selects the existing WASIp1-only build.rs gate so the shadow allocator headers are not selected for the real WASIp1 target; the four C implementation bodies remain stock. The argv recipe records the actual four SDK34 C driver previews and four ordinary C compilations, with standard WASIp1 sysroot, `-O3 -ffunction-sections -fdata-sections` and no shim inclusion. This is not a claim that the historical Cargo cc argv has been recovered.

Check actual dependencies against the selected crate, SDK target/system headers and Clang resource headers. No host or wasm-shim headers. Require the real same-index callable standard allocator imports `malloc`, `calloc`, and `free` with WASIp1 types and no unresolved Rust shim aliases. Compare each prior bundled C member's ABI to the new real object, including physical typed external symbols and CODE/data extents. Do not use fake allocator aliases or rebuild the unchanged Rust crate when only these four native provider objects are needed.

Actual observed component result: four genuine C objects, 135,662 logical bytes, 137 unique strong callable definitions with exact old/new physical ABI, no extra/missing/duplicate strong definitions, no shim undefined references. The function/data extent counts agree; bit-identical CODE or data contents are not claimed.

## 3. Remaining acceptance

Both provider results are separate from a complete scientific module. A later actual link must maintain strict unresolved-symbol reporting, a single SDK command CRT, an effective sole derived same-version libc, exact existing Rust libraries in their approved order, and select the four genuine LZ4 direct objects before the unchanged old lazy Rust archive. Require actual archive-extraction evidence (no affected old four members or independently extracted original SDK libc), actual physical module/import and capacity checks, and finally the actual unchanged original fixture in the same guest with durable retrieval. No new success claim follows simply from these sources.

## Upstream source and notices

Official WASI-SDK and wasi-libc versions, immutable Git source pins and compiler source evidence are recorded in the JSON. The [upstream wasi-libc multi-license notice](wasi-libc-LICENSE) is retained unaltered. For the narrow copied header patch use the MIT option; the exact [upstream MIT license text](../../../../fixtures/site-wasi/shim/LICENSE-MIT) is already retained in this repository. Other upstream license alternatives remain at the exact source revision. No allocator or musl source implementation is redistributed in this checkpoint; preserve the original notices if independently materializing them. The bundled LZ4 and xxHash source and the Rust wrapper have their own licenses; preserve the original crate and vendored notices listed by the existing profile and source lock. No LZ4 source body, private compiled body, runtime receipt or raw archive is published here.
