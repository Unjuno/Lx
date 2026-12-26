# Stock PySCF / libcint F12-ON WASIp1 source preflight

This is a read-only **source-preflight** recipe for a separate stock F12-ON
profile. It does not alter the [ordinary H₂ F12-OFF recipe](../pyscf-ordinary-h2/README.md),
generate headers, compile or link a native module, import Python packages,
run a guest, or activate a Site.

## Verified local work and limits

The reported local compile-only work used official PySCF 2.8.0 and libcint
6.1.1 source, WASI SDK 34 Linux x86-64 / clang resource version 23, target
`wasm32-wasip1`, stock F12-ON flags, and measured generated configuration
headers. The 28-role stock dependency-only batch succeeded (760 dependency
rows). All 28 stock roles (18 libcint and 10 PySCF) and the three F12
roles actually compiled as relocatable Wasm objects with compiler return
code 0; all 31 have independent current structural/dependency evidence.
The measured dependency counts are listed in the lock (total 848). This
supersedes the earlier 14-role, 399-row report, not its evidence. The
31 actual objects total 29,765,710 bytes; observed diagnostics were 54
warnings and zero errors. The
three-role F12 dependency-only batch measured 88 rows; the 95.26 MiB
coefficient is a real dependency of the large `stg_roots.c` role. No
target library, final link, Python extension import, RHF, portable-materials
computation, full F12 engine, or formal Site admission is asserted.


One first-group object initially hit a strict parser limitation, not a
compiler failure: a relocation of type `R_WASM_GLOBAL_INDEX_LEB` referenced
the undefined DATA symbol `stderr`. The official [LLVM 23.1.0 reader
implementation](https://github.com/llvm/llvm-project/blob/ea7d852a70e8bdfaf601d6626a760f9771b2c4b4/llvm/lib/Object/WasmObjectFile.cpp#L1088-L1100)
allows DATA/function references to GOT entries for this relocation. The
[writer](https://github.com/llvm/llvm-project/blob/ea7d852a70e8bdfaf601d6626a760f9771b2c4b4/llvm/lib/MC/WasmObjectWriter.cpp)
assigns provisional imported globals. The corrected local observer checked
the actual padded u32 immediate after `global.get`, the matching
`GOT.mem` import with mutable i32 wire and exact symbol name, plus frame,
index and overlap bounds. The same retained object had four matching GOT
relocations and all 24 relocations structurally accepted without recompiling.
The I32 global-index relocation rule was not broadened. This is not full
instruction validation or a linker proof. The LLVM release semantic
reference is not an independent proof of the SDK vendored commit.

The large `stg_roots.c` compiler run succeeded, producing a 28,543,708-byte
relocatable Wasm object. The initial observer's 8 MiB object ceiling was
insufficient. A nonauthor independently examined the same retained object
under a 64 MiB ceiling, keeping the structural checks unchanged; no
recompile was needed. This is a bounded observer correction, not proof of
runtime behavior or general permission to increase compilation limits.

## Public source identities

The lock records 54 selected official public source/header/template/notice
files (1,894,139 bytes), plus three official F12 source files (34,525 bytes)
and the 99,882,018-byte official coefficient file. No upstream file body,
private object, native runtime, generated private header, or captured
dependency dump is distributed here. The operator supplies an official
source checkout of each pinned commit. Default verification reads exactly
57 selected regular files, totaling 1,928,664 bytes; opt in to verify the
coefficient to verify all 58 files, totaling 101,810,682 bytes. Each file is
streamed with SHA-256 and Git blob SHA-1 from the same file descriptor.
A selected-source GO is not a whole-checkout or generated-header GO.

The exact upstream LICENSE and NOTICE roles are included in the public
source lock. See the existing
[PySCF LICENSE](../pyscf-ordinary-h2/upstream-notices/PySCF-2.8.0/LICENSE),
[PySCF NOTICE](../pyscf-ordinary-h2/upstream-notices/PySCF-2.8.0/NOTICE)
and [libcint LICENSE](../pyscf-ordinary-h2/upstream-notices/libcint-6.1.1/LICENSE).
This recipe does not grant redistribution rights for additional dependencies,
generated files, or private artifacts.

## Verify without building

On a Linux or other supported POSIX build host with Python 3.10+:

```sh
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py check pyscf-stock-f12-wasip1
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py test pyscf-stock-f12-wasip1
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run pyscf-stock-f12-wasip1 verify_source.py -- plan
python3 -IB sites/l1/gpt-sites-runtime/recipes/run-recipe.py run pyscf-stock-f12-wasip1 verify_source.py -- verify --pyscf-root /path/to/pinned-pyscf --libcint-root /path/to/pinned-libcint
```

Add `--include-coefficient` only to verify the genuine 95.26 MiB coefficient
file, not to copy it or generate code. The test suite uses small synthetic
files and metadata checks, not a compiler, the real scientific program, or a
guest.

## Separate compile prerequisites (not executed by this recipe)

The measured profile used `--no-default-config --target=wasm32-wasip1`,
an explicit SDK sysroot and clang resource directory, `-O2 -DNDEBUG
-std=gnu11 -fPIC`. The 18 libcint stock and three F12 roles also used
`-DWITH_F12 -DMIN_EXPCUTOFF=20 -DKEEP_GOING`; the ten PySCF roles did not.
The stock target header options in the lock reflect the actual measured
configuration: expl/sqrtl available, quadmath absent, HAVE_FABSL not set by
stock CMake, no I8/cache-size I8, range Coulomb enabled, version 6.1.1.
The generated headers are a separate operator prerequisite, not reconstructed
or shipped here. The measured include order was generated libcint include,
selected stock libcint src, generated libcint src; F12 roles additionally
prepended the fresh F12 stock source directory. The PySCF roles used
separate generated PySCF config, public PySCF library, and generated
libcint include directories in that order. A separately authorized
compile used `-MD -MF <dependency-file> -MT <object-name> -c <source> -o <object>`.
Audit actual dependency membership and raw object structure, not simply
compiler exit status. The lock records observed dependency counts, not
portable hashes of generated or private build artifacts.

A source preflight or compile-only result never supplies the original
scientific execution or durable Site readback. Keep the previous ordinary
profile, this F12-ON stock scope, and any future full native link distinct.
