# JAX native utility: WASI syntax gate

This is one local syntax-only build check. It does not establish that JAX imports or computes gradients in LX. It does not link any native extension, build XLA, run a Wasm guest or change Sites.

The genuine `jaxlib/utils.cc` from JAX 0.5.3 was checked against the archived CPython 3.15.2 WASI headers using SDK 34. All 150 pinned Git blobs match the complete recursive header inputs and original dependency declarations: JAX `c8032a99`, XLA `df971129` (dependency metadata only), nanobind `b4b93311`, and Abseil `fb3621f4`. The single XLA-configured Jetson header patch is preserved as an overlay; the Windows Bazel patch does not touch this translation unit's headers.

One compiler call passed in **3.959 s**. The compiler emitted only deprecated-builtin warnings from Abseil, no fatal diagnostics. See [receipt.json](receipt.json) and [source-manifest.json](source-manifest.json).

The earlier archived guest actually stopped at missing `jaxlib.cpu_feature_guard`. Its WASM object alone is not a loadable CPython module. JAX then requires `jaxlib.utils` and the XLA client; this gate resolves the previous missing header diagnostic only. Do not count JAX, XLA or optimized gradient workloads as supported.

From exact local source checkouts and pinned WASI tooling:

```sh
python -B restore_from_checkouts.py /tmp/lx-jax-closure /path/to/jax /path/to/xla /path/to/nanobind /path/to/abseil
python -B static_gate.py /tmp/lx-jax-closure /path/to/Python-3.15.2 /path/to/wasi-sdk-34.0
```

The gate exclusively creates an attempt directory and records start and terminal separately. If the terminal is unavailable, hold the attempt instead of replaying it.
