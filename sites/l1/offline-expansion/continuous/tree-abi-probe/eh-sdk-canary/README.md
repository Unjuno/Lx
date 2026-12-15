# WASI SDK C++ exception linkage canary

**Link and static inspection passed. No guest, model, or Site was run.**
This is a distinct two-function SDK test; it does not resume, replay, or
resolve the missing terminal of the LightGBM model link P13. No LightGBM
or XGBoost source is linked here.

P20 ran once under the pinned WASI SDK 34, clang++ 23.1.0, for
`wasm32-wasip1`. The source forces a throw in a non-inlined function
and a typed catch in main. The build enables Wasm exceptions at
`-O0` and links the exact SDK EH `libunwind.a` archive by path.
The link map attributes `_Unwind_RaiseException` to
`libunwind.a(Unwind-wasm.c.o)` and `__cxa_throw` to
`libc++abi.a(cxa_exception.cpp.o)`. No stubs or host callbacks were supplied.

The 321,772-byte result has just seven WASI Preview 1 function imports,
one defined EH tag, and one unshared wasm32 memory with 2 initial and 256
maximum pages (128 KiB and 16 MiB). The independent section reader and
LLVM's `llvm-objdump -h` both passed. Disassembly of the same artifact
shows legacy `try`, `catch 0`, `rethrow 1` in main,
`throw 0` in the unwinder, and also 13 `try_table` instructions elsewhere.
Pin and validate the exact target engine's support for both instruction
forms before treating this as runnable on LX. Static success does not
establish runtime EH, whether this binary loads on LX, or whether a
full LightGBM link, scoring run, or Python package works.

[Evidence](evidence.json) records the normalized attempt, stop, SHA-256
receipts, import list, and disassembly observations. It does not include
binaries or host-specific paths. The executed script and source are
included; only run the recipe in a fresh authorized output directory:

```sh
sh link-once.sh ABSOLUTE_PINNED_WASI_SDK_DIR NEW_ABSOLUTE_OUTPUT_DIR
```

The command performs one link (40 seconds plus 3 seconds termination
grace; linker threads=1) and static inspection, never a guest invocation.
The reported linear-memory maximum is a linker configuration, not a
measured LX limit. Do not automatically replay any attempt without a
terminal.
