# Apache Arrow 20.0.0 stock builder WASIp1 compile-only route

This source-preflight and compile-plan package records real stock Arrow
relocatable Wasm object evidence for a finite builder path. It is not a
complete Arrow port, Python extension, DuckDB Table registration, final
link, guest calculation, result retention, or Site activation.

## Inputs

Use the exact official [Apache Arrow 20.0.0 release](https://github.com/apache/arrow/tree/apache-arrow-20.0.0)
and [WASI SDK 34.0](https://github.com/WebAssembly/wasi-sdk/releases/tag/wasi-sdk-34).
The selected 93 public source/header files carry exact SHA-256 and Git blob
identities in `provider-evidence.json`. The upstream release archive pin
is recorded; the measured source custody was selected official tag blobs,
not a successfully downloaded whole release archive. The recipe checks
selected files, not the identity of every unselected file in a full checkout.
No generated configuration header is invented, no upstream bodies or
compiled artifacts are bundled. Preserve the official Arrow
[LICENSE](https://github.com/apache/arrow/blob/apache-arrow-20.0.0/LICENSE.txt)
and [NOTICE](https://github.com/apache/arrow/blob/apache-arrow-20.0.0/NOTICE.txt)
with the source and any distribution; this recipe does not grant a
distribution license for other dependencies.

## Stage and plan

The entrypoint is offline. It writes exact selected stock source copies in
a fresh private overlay, then emits one explicit compile-only command for
each of 13 distinct stock roles. It does not itself execute Clang or link
objects. Use canonical absolute directories without whitespace, distinct
source, overlay, SDK and output roots.

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py check arrow-stock-builder-wasip1
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py test arrow-stock-builder-wasip1
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow-stock-builder-wasip1 prepare.py -- \
  stage --source "$ARROW_SOURCE" --overlay "$ARROW_OVERLAY"
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run arrow-stock-builder-wasip1 prepare.py -- \
  plan --overlay "$ARROW_OVERLAY" --sdk "$SDK" --out "$OUTPUT"
```

The compiler plan pins the native `clang-23` executable, invokes its C++
driver with explicit `wasm32-wasip1` target, sysroot, resource directory,
exception profile, source-group includes, C++17 and `-c` only. An optional
`--host-libedit-dir` supplies a verified native loader dependency if the SDK
requires it, never a target library. The plan describes fresh output and
temporary directories and exact environment. A separately authorized
operator may create those directories and execute the emitted argv one role
at a time under its own CPU, memory, disk and deadline controls. Do not
link, install, execute or silently recompile existing retained objects.

The emitted command plan is a reproducible stock source-group profile, not
a byte-identical replay guarantee across different source paths, host tools
or historical environments. The source-preflight code checks the selected
source identities and compiler anchor, not the entire SDK tree or final
linker closure. It does not substitute host libraries for target roles.

## Actual measured boundary

The finite stock builder source path produced 13 distinct relocatable Wasm
objects through actual compile-only steps. Independent current object proofs
verified their selected strong definitions and observed dependency roles.
The 13 include the recovered nested and union builders; the original union
observer expected a complete-object C1 constructor and held, but its
current output contains the genuine strong base-object C2 constructor
that the retained original builder demand actually names. No alias is
invented. The independently verified BooleanBuilder ABI matches the exact
original C1 demand; multiple constructor names sharing one physical index
are not counted as separate required owners.

For the original builder object's 138 observed callable undefined names,
112 are Arrow names and 26 are toolchain/libc names. The finite measured
provider additions cover 82 distinct Arrow names with exact typed strong
wire matches. Eight additional prior owner wires are expected from the old
finite provider lock, not independently revalidated by these 13 objects.
Twenty-two Arrow names remain outside those two groups. This is not a
complete transitive link graph, and the separate historical Table2 role
overlap remains unconfirmed. No full provider closure, executable final
link, Python initialization, DuckDB Table registration, guest/result or
formal Site claim follows.

See `provider-evidence.json` for the exact public source pins, measured
objects, dependency geometry and scope. The deterministic package tests
verify the source-lock structure and command projection, not a new native
compile.
