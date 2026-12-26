# h5py 3.13.0 on WASIp1: source preflight and native-object plan

This recipe documents and plans the **genuine upstream** h5py 3.13.0 Cython and C extension route to `wasm32-wasip1`. The preflight checks pinned public input material and emits a declarative command plan. It does not download, extract, install, run Cython, invoke a compiler, execute target code, link an executable, or activate a Site. The dispatcher tests are tooling tests, not scientific tests.

## Inputs and rights

- h5py 3.13.0 official source distribution and Cython 3.0.12 official pure Python wheel: exact public archive hashes in `recipe.json`.
- NumPy 2.2.6 official Cython declarations at the pinned public Git commit, kept separate from the **target** NumPy consumer-header tree. The declarations are not a NumPy runtime.
- CPython 3.13.18 official source archive, a separately verified WASIp1 configured include tree, and WASI SDK 34.0 (Clang 23.1.0). The exact SDK distribution may require a compatible verified host libedit; do not substitute a host target or change the system installation.
- HDF5 1.14.6 with target source/build/HL/subfiling headers and serial configuration; zlib 1.3.2. These are separately verified target prerequisites, not source archives bundled here. The previous local HDF5 target provider used private source adaptations; **this recipe contains no HDF5 adaptation text or redistributed source** and does not assert stock HDF5 builds unmodified.

Retain the licenses and notices from each official input, including h5py's `LICENSE` and `lzf/LICENSE.txt`, the Cython wheel's COPYING and LICENSE files, NumPy's LICENSE and bundled notices, CPython's LICENSE, and applicable HDF5/zlib/SDK notices. This recipe contains only authored workflow code, public input identities and scoped measurement summaries; no upstream implementation files, generated C bodies, binaries or private workspace paths.

## Reproduction sequence (plan, not automatically executed)

1. Stage verified official source, pure host Cython, and NumPy declarations in isolated caller-provided directories. `prepare.py` can verify the 86 selected h5py source files, the four declaration/notice files, and the explicitly supplied archive files against the lock. No unselected file contents are read.
2. In a fresh h5py working copy, run the stock `api_gen.run()` with HDF5 version 1.14.6, MPI off, ROS3 off and direct VFD off; generate the stock Cython binding inputs. Supply the declared target version configuration.
3. Generate each of the official 24 Cython module C files with the exact pure Cython 3.0.12 tool, NumPy declarations and source root. The `COMPLEX256_SUPPORT=True` compile-time parameter is justified by **measured target** ABI assertions: CHAR_BIT=8, NPY_BITSOF_LONGDOUBLE=128, NPY_COMPLEX256=NPY_CLONGDOUBLE and sizeof(npy_complex256)=32. Do not infer this from host NumPy. Pointer, long and size_t are 4 bytes; long double is 16 bytes for the measured target. A mismatched target must fail closed, not reuse this option.
4. Resolve actual target dependencies using the verified CPython configuration/source headers, HDF5 build/source/subfiling/HL headers, h5py/LZF headers, and target NumPy consumer headers. The dependency-only `-M` plan and subsequent `-c -MD` plan are separate. A successful dependency check is not a successful C compilation. Compare the actual dependency graph when executing outside this preflight.
5. Compile each distinct target C module as a relocatable Wasm object, preserving the explicit profile in `profile.json` (C11, SJLJ/standard EH, WASI signal emulation, HDF5 API compatibility macros). Retain exact target dependency, compiler and typed-object evidence. For the stock h5z LZF provider, compile only the official vendored filter, compress and decompress roles, not the example program. The filter's actual unresolved calls establish the succeeding two provider demands; do not fabricate declarations or aliases.
6. Stop before package runtime or linking unless the separate native data/relocation/typed provider graph and genuine NumPy runtime are resolved. Fully qualified static Python module registration is a prospective integration design, not a proven import path.

Command plans use symbolic placeholders for the caller's verified local inputs and fresh outputs. They are argument arrays with no shell execution. Review them against the actual target configuration before running independently.

## Retained measured stage

The prior local work, with independent same-current verification, produced:

| stage | measured result |
|---|---:|
| selected h5py upstream files | 86, 729,463 bytes |
| pure Cython tool files | 303 |
| generated C module roles | 24, 23,531,783 bytes |
| remaining 23 dependency-only role rows | 6,793 (320 unique named dependencies) |
| earlier defs dependency rows | 291 |
| target module objects | 24, 7,926,223 bytes, 6,714 CODE frames |
| strong typed module initializers | 24, () → i32 |
| stock LZF target objects | 3, 8,663 bytes, 7 CODE frames |
| LZF dependency rows | 108 |
| external callable name/wire candidates after internal LZF join | 604, no measured same-name wire conflict |

The LZF filter's actual h5z registration demand is resolved by a strong target function, and its actual compress/decompress demands are resolved by the two stock vendor objects. This is a callable-object join, not a whole link. Warning streams were nonempty (Cython compile-time IF deprecation and target macro/qualifier diagnostics, including LZF warnings); no warning-free claim.

## Remaining genuine runtime work

A target NumPy runtime is mandatory: h5py eagerly consumes the genuine NumPy C API, converters and multiple extension modules before file operations. Header ABI checks, generated C and Wasm object counts do not imply target NumPy import. A native static HDF5/HL/zlib/CPython/SDK provider inventory and data/relocation/typed callable closure, true built-in module registration, and target Python package/stdlib resources must all be resolved separately. The original scientific workflow, result preservation and formal Site execution remain unverified here. No Pyodide or host runtime substitute is accepted as WASIp1 equivalence.

The original HDF5 workflow includes intentional file removal after fresh read-only reopen and verification; a final absent file is not itself a failure. This source recipe does not embed the original private input, expected output, donor or a guest runner.

## Usage

`python3 prepare.py plan` prints the declarative plan only.

`python3 prepare.py verify-source --h5py-source <verified-source-dir> --numpy-declarations <verified-declarations-dir>` hashes the selected known source inputs only.

`python3 prepare.py verify-archives --h5py-archive <file> --cython-wheel <file> --cpython-archive <file> --sdk-archive <file>` checks the explicit official archive sizes and SHA-256 pins; it does not extract or install them.

Use the existing repository recipe dispatcher for source-tooling checks after review. No CI workflow change, branch merge, compiler execution or publication is implied by this held source package.
