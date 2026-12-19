# PyWavelets 1.8.0 db2: original periodization kernels in standalone WebAssembly

This local evidence isolates the **source-identical C convolution functions and
db2 coefficient table** from [upstream PyWavelets 1.8.0](https://github.com/PyWavelets/pywt/tree/v1.8.0).
A small driver admits four bounded input widths and exposes fixed-size arrays.
This is a scientific-kernel test, not a WASI Python extension or a hosted LX job.

The first case has the same `[0,1,…,15]`, db2 and periodization as the
[old Linux acceptance](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L15).
Two additional cases cover cyclic boundaries and signed, non-ramp coefficients.
The 3,131-byte standalone module imports nothing and has two 64-KiB memory
pages. In one instance, all 40 coefficients and all reconstructed samples
matched the genuine native PyWavelets 1.8.0 reference with zero measured
difference; original samples reconstructed within 5.33e−15. Twelve calls with
unsupported widths were refused before calculation.

## Reproduce locally

Obtain these unchanged files from the v1.8.0 upstream tag into an isolated input
directory: `pywt/_extensions/c/convolution.template.c`,
`pywt/_extensions/c/wavelets_coeffs.template.h`,
`pywt/_extensions/c/wavelets.c` and `LICENSE`. Put them at that directory's
top level under their original filenames. The builder checks each original
Git blob ID before reading the functions it needs. The extracted C remains
under the upstream MIT license; preserve the license beside any redistributed
extraction. Use clang and wasm-ld 19.1.7; toolchain packages are not included.

```sh
p=docs/lx-offline/legacy-db2-c-kernel
python3 -IB "$p/build_local.py" UPSTREAM_FILES NEW_OUTPUT
node "$p/exercise.mjs" NEW_OUTPUT/db2.wasm "$p/example.json" > NEW_OUTPUT/result.json
python3 -B "$p/verify_reference.py" "$p/example.json" NEW_OUTPUT/result.json
```

The last step needs the **official native Linux PyWavelets 1.8.0** build only as
an independent comparison. It does not add a Linux runner or a runtime
dependency to the Site.

## Evidence boundary

[The local record](evidence.json) is for this narrow numerical scope. A separate
pure-Python formula passed the same three numerical examples through the
repository project launcher on a mixed local WASI pairing (v71-source binary
and public v39 library ZIP). That run did not import PyWavelets and is a
transport diagnosis, not evidence that the old distribution was ported.
The official ordinary LX project ZIP does not load native extensions. Matching
the original Python API needs a separately pinned CPython/WASI/NumPy link and
static registration. Hosted execution, receipt lookup and result retention are
still unverified for this workflow.
