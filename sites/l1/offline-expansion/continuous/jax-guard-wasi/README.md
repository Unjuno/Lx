# Genuine JAX CPU guard import path for offline LX

The actual JAX 0.5.3 guard is the next buildable native extension. Its unmodified C file (JAX revision `c8032a99`, Git blob `d18478eb`, SHA-256 `72f0172a…`) depends only on the CPython/stdint headers and the CPython/WASI symbols. One static inittab adapter registers the original initialization function under `jaxlib.cpu_feature_guard`. Its target's upstream non-x86 behavior returns `None`; this is not an x86 feature test.

The incremental closure adds that C translation unit and adapter only; the interpreter is the same pre-existing, separately pinned Sparse LX donor, **not** a minimal standalone CPython build. It does not add a replacement for JAX, `utils`, native Abseil/nanobind, or XLA.

- [Build receipt](build-terminal.json): compact link 31,937,824 bytes; LX-metered 32,363,855 bytes, memory 640 to 1,536 pages, 42 admitted WASI function imports, and the real `__l1_remaining` export.
- [Loader preflight](loader-preflight.json): Node v24.24.0, original archived loader/shim/plot tables, accepted the exact module. No guest in this step.
- [Diagnostic project manifest](project-manifest.json): JAX-only original import prefix and deterministic release metadata, 77,506-byte compressed ZIP, not a distribution or full JAX wheel.

## Reproduce locally

Use the original upstream `jaxlib/cpu_feature_guard.c` and local checkouts pinned in `stage_project.py`. Use the exact archived Sparse donor object set (312 checked inputs), WASI SDK 34 and pinned WABT binaries. The scripts reject changed inputs.

```sh
python -B build_guard.py DONOR_BUILD_ROOT WABT_BIN ORIGINAL_GUARD_C FRESH_BUILD_DIR --build
python -B stage_project.py JAX_CHECKOUT TYPING_EXTENSIONS_CHECKOUT project.zip
node run_guard.mjs FRESH_BUILD_DIR/metered.wasm EXACT_SHA STDLIB_ZIP LOADER_DIR ASSETS_DIR - --verify-only
```

Verification alone does not start a guest. The explicitly enabled diagnostic uses one fresh receipt directory, 300M metered LX units, up to 96 MiB linear memory, and the original loader's read-only ZIP mounts. Bound it with a 20-second outer timeout. Never re-issue an attempt with unknown termination. A built-in guard check is **not** full JAX import or autodiff compatibility.
