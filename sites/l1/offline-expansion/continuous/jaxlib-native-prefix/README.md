# jaxlib 0.5.3 native entry-point preflight

This is **not** a JAX gradient or a loadable module. It explains what
is missing after the [real JAX import](../autodiff-source-boundary/README.md)
stopped at `jaxlib.cpu_feature_guard`.

Using [JAX source c8032a99](https://github.com/jax-ml/jax/tree/c8032a9904eeb2410995425f817929f507fe22d5),
the unmodified `jaxlib/cpu_feature_guard.c` compiles for wasm32-wasip1.
The [object inspection](object.json) found the real CPython initialization
symbol, but the object still needs CPython and WebAssembly runtime symbols.
No shared object was linked or loaded, no feature check was disabled, and
no guest was started. The next [native import](https://github.com/jax-ml/jax/blob/c8032a9904eeb2410995425f817929f507fe22d5/jax/_src/lib/__init__.py#L83-L88),
`jaxlib.utils`, needs nanobind headers not supplied by the retained WASI
SDK and CPython include paths. This is a toolchain dependency, not proof
that JAX is impossible. Supplying the headers alone cannot supply XLA.

Pass unpacked source roots for the pinned JAX revision, configured CPython
3.15.2 cross-build and WASI SDK 34.0 x86-64 host. The script checks the
two upstream sources, Python.h, the guest pyconfig.h, clang and llvm-nm.
It reports the C++ syntax result as data, not a guest success.

```sh
python -B check_prefix.py "$JAX" "$CPYTHON" "$WASI_SDK"
```
