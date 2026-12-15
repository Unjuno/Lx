# CVXPY → OSQP: two measured import boundaries

**Blocked, not an LX solve.** Two separate offline CPython 3.15.2 WASI guests ran the same
[bounded problem](cvxpy_osqp_qp.py) using the [Sparse pair](../EXACT-RUNTIME-MATRIX.md).
These are diagnostic subsets of [CVXPY 1.6.5](https://github.com/cvxpy/cvxpy/tree/855923ca93d8d28342e2c6340bdbe3790981198f),
not complete distributions, Site tests, or replacements for OSQP.

| Input project | First observed failure in `import cvxpy` | Fuel / 650,000,000 |
| --- | --- | ---: |
| [Original prefix](cvxpy-osqp-result.json), 61 upstream modules, 125,807 B | `lin_ops/canon_backend.py:25` needs `scipy.signal.convolve` | 400,050,812 |
| [Expanded slice](cvxpy-osqp-lazy-result.json), 160 modules including all 104 atoms, 261,740 B | `atoms/quantum_rel_entr.py:20` needs `scipy.stats.entropy` | 444,694,231 |

Each ZIP also includes the release version file and license. Both guests exited 1, not a
fuel timeout. The [patch](lazy-convolve.patch) moves one import to the sole callback
that uses it. It does not implement convolution or change numeric expressions. The
second slice adds files as well, so this is not a timing comparison. Neither guest
reached problem construction or solver selection.

## What must pass

Minimize `(x−4)² + (y−5)²` on `x,y ≥ 0, 2x+y ≤ 8`. For every feasible point,
`f−5 = (x−2)² + (y−4)² + 2(8−2x−y) ≥ 0`. The unique optimum is `(2,4)`;
the budget multiplier is 2. The fixture requires OSQP, optimal status and a
finite certificate within 1e−6. A separate host SciPy 1.17.0 SLSQP cross-check
gave 4.999999999999977 and multiplier 2; this is not evidence of OSQP execution.

## Rebuild the diagnostic inputs

From a clean local checkout of the pinned upstream CVXPY revision, using host
Python 3.12.16 and zlib 1.4 as recorded here:

```sh
python build_prefix.py /path/to/cvxpy original.zip
python build_prefix.py /path/to/cvxpy lazy.zip --lazy
```

The builder verifies the source set and output ZIP hashes, runs no upstream setup
code, and rejects an existing output path. The two expected hashes are in the
receipts. In each case the measured source is the exact bytes of
`b'import sys\nsys.path.insert(0, "/work/project.zip")\n'` followed by the
unmodified fixture. The project was mounted read-only as `/work/project.zip`
using the [v43 loader](../../../../../recovery/v43/source/fixtures/site-wasi/site-wasi-runtime.mjs)
(SHA-256 `4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5`).
The pinned WASM, Python ZIP and plotting assets must be supplied independently.

## Native boundary still ahead

The [historical lock](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/wheel-lock.json)
pins CVXPY 1.6.5 and OSQP 1.0.4 to **cp312 manylinux x86-64**, not CPython 3.15 WASI.
[OSQP's Python package](https://github.com/osqp/osqp-python/blob/a8b8eaefc3bb3bccaa992e2b2e456bd6cc8fcfaa/pyproject.toml)
requires Jinja2, NumPy, SciPy, setuptools and joblib. Its
[builtin backend](https://github.com/osqp/osqp-python/blob/a8b8eaefc3bb3bccaa992e2b2e456bd6cc8fcfaa/src/osqp/interface.py#L16-L35)
loads `osqp.ext_builtin`, a [pybind11 module linked to OSQP v1.0.0 `osqpstatic`](https://github.com/osqp/osqp-python/blob/a8b8eaefc3bb3bccaa992e2b2e456bd6cc8fcfaa/CMakeLists.txt#L27-L43).
The pinned build uses 32-bit indices (`OSQP_USE_LONG=OFF`); its
[interface](https://github.com/osqp/osqp-python/blob/a8b8eaefc3bb3bccaa992e2b2e456bd6cc8fcfaa/src/osqp/interface.py#L143-L153)
reads scalar and index widths from the extension. A compatible WASI build plus
the rest of the CVXPY import closure is needed. Removing a Python import, a
HiGHS success, or solving this QP analytically cannot establish that compatibility.

The later [metered LX OSQP Python run](METERED-OSQP.md) passed its fixed three-variable QP through the genuine public OSQP API. That result is separate from the CVXPY and Wasmtime boundaries above; no hosted support is claimed.
