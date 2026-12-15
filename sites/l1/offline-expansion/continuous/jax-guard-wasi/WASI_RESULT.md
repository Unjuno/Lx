# Offline LX guest result

The genuine JAX 0.5.3 CPU guard was imported as the built-in native module `jaxlib.cpu_feature_guard`. Calling its original `check_cpu_features()` returned `None`, as expected on non-x86 WASI.

The same guest then attempted real `import jax`. It advanced past the prior missing CPU guard at `jax/_src/lib/__init__.py:83` and stopped at **`ModuleNotFoundError: jaxlib.utils`**, `jax/_src/lib/__init__.py:86`. It did not import all of JAX, build an XLA backend, or execute autodiff.

- One local guest. Observed start and stop, guest exit 0, no stderr or trap.
- 97,094,309 of 300,000,000 metered LX units; 921.149 ms for the recorded guest section; 96 MiB linear-memory cap, not measured memory usage.
- 251-byte stdout, SHA-256 `67e63303104a0a730f1ce093eacabb7b481d7a93f072071c14c151e4520b461b`.
- Exact metered module `a91dbb6f9463372285ce41dbff42664a7f47fafef752eee61947e86bbeda5cf7`; [attempt](guest-attempt.json) and [terminal](guest-terminal.json).

## Next native boundary

The separate syntax-only gate already accepted the genuine `jaxlib/utils.cc` under pinned SDK34, CPython 3.15.2, and exact Abseil and nanobind headers. That check did not produce a linked extension. Next, compile the original translation unit to one object with those same headers and have pinned `llvm-nm -u --demangle` inventory the actual unresolved symbols. Resolve it against the original nanobind library and only the required genuine Abseil implementation targets, including the registered native Mutex surface. The genuine XLA client/backend is a later gate. No substitution or compiler follow-up ran as part of this guest.
