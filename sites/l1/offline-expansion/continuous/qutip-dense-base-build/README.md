# QuTiP Dense and Base object-only gates

Original QuTiP 5.2.0 Dense and Base compiled to separate relocatable WASI objects with genuine `PyInit_dense` and `PyInit_base` definitions. This was not a final link, guest, QuTiP import, or Qobj pass. The first Dense dependency gate correctly stopped at an unexpected Cython depfile; the later distinct Clang-only command used the retained C++ and independently verified the omitted declaration. Compare [first gate](compile-journal-1/terminal.json), [Dense object receipt](clang-journal-1/terminal.json), and [Base object receipt](base-compile-journal-1/terminal.json).

The [Dense provider inventory](dense-providers.json) maps all 225 undefined linker symbols to already identified CPython/WASI libc/linker providers. Runtime Cython capsule/module imports are a separate issue. Source pin identities are retained; upstream sources and generated objects are not distributed here.
