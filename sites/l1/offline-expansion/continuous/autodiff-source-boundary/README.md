# PyTorch and JAX: real import boundaries in offline LX

**Neither API reached a gradient.** The [guest receipt](receipt.json) is from one
local CPython 3.15.2 wasm32-wasi guest, not a hosted run. The two imports
ran independently inside that guest. The probe catches and reports each
exception, so guest exit 0 only means it recorded both results. The Node
wrapper intentionally returned 2. No native wheel was loaded, no API was
mocked, and no production image or registry changed.

| Target | First observed failure |
| --- | --- |
| PyTorch 2.7.1 CPU | [torch/__init__.py:312](https://github.com/pytorch/pytorch/blob/e2d141dbde55c2a4370fac5165b0561b6af4798b/torch/__init__.py#L312) attempts to load libtorch_global_deps via ctypes.CDLL. The guest raised `OSError: ctypes is unavailable on wasm32-wasi`. |
| JAX 0.5.3 with jaxlib 0.5.3 source metadata | [jax/_src/lib/__init__.py:83](https://github.com/jax-ml/jax/blob/c8032a9904eeb2410995425f817929f507fe22d5/jax/_src/lib/__init__.py#L83) raised `ModuleNotFoundError: No module named 'jaxlib.cpu_feature_guard'`. It is a [compiled extension](https://github.com/jax-ml/jax/blob/c8032a9904eeb2410995425f817929f507fe22d5/jaxlib/BUILD#L197-L209), not a Python file. |

These are the first blockers on **this** source-prefix overlay, not claims
that a future native port is impossible. PyTorch still needs a compatible
libtorch and torch._C; JAX needs a compatible jaxlib and XLA path. The
[legacy lock](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/wheel-lock.json)
specifies CPython 3.12 manylinux x86-64 for torch and jaxlib, not WASI.
JAX's pure-Python wheel alone cannot resolve the extension. Removing the
guard or pretending ctypes succeeded would not supply those libraries.

## What was measured

The [test](probe.py) includes the [legacy gradient fixtures](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L17-L18)
and a two-parameter loss
`(u−2v−1)² + (2u+v)² + (3u−4)² + u²v²`.
At (3/2, −1/2), the exact value is 149/16 and gradient (67/4, −13/4).
The [host reference](stage.py) takes centered differences with rational
arithmetic; they are exact because each single-coordinate slice has degree
at most two. These are **expected** answers, not outputs of either backend.

The [input manifest](pins.json) identifies 27 Git blobs from the legacy
release, PyTorch v2.7.1, JAX jax-v0.5.3 and typing_extensions 4.16.0. Only
the import prefix up to the observed errors is staged, not entire wheels.
The stage script mirrors JAX release metadata and the jaxlib init/version
layout and generates CPU metadata from the PyTorch build template.
No third-party source or binary is distributed here. Two builds produced
the same 14,546,926-byte overlay. The diagnostic used 161,390,602 of
650,000,000 fuel in 1,358.183 ms (one guest, excluding WASM compilation);
499 stdout bytes, empty stderr, no trap. No hosted timing is implied.

## Reproduce without installing packages

Supply an existing archived LX directory containing the pinned
`l1-numpy-metered.wasm`, `python315-l1.zip`, and `shim-candidate/`.
Under `SOURCES`, place the exact Git blob bytes listed in `pins.json` as
`OWNER/REPOSITORY/path` at the given revisions, preserving empty files.
Python 3.12 and Node 24 were used. Run from this directory:

```sh
python -B stage.py "$SOURCES" "$ARCHIVE" "$NEW_ZIP"
node replay.mjs "$ARCHIVE" "$NEW_ZIP" --verify-only
```

Verification does not start a guest. For a deliberate new diagnostic
only, supply a fresh private empty directory (mode 0700):

```sh
node replay.mjs "$ARCHIVE" "$NEW_ZIP" --run "$ATTEMPT"
```

A started marker without a terminal record means **hold**, not retry.
