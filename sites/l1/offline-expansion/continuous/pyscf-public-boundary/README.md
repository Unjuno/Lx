# Why the public PySCF 2.8.0 import stops on this archived LX profile

**Status: statically blocked, not a guest failure.** This inspection pins
the [PySCF v2.8.0 tag](https://github.com/pyscf/pyscf/tree/acfb757507f6697074cba1999da5376965d3f2d2)
and the exact archived WASI profile previously used for the scoped
[`cg_spin` result](../pyscf-ase-components/). That numerical result is unchanged.
No public PySCF import or calculation, host native-Linux backend, live
Sites test, or retry took place. The static blocker is for the specified
isolated archive and default configuration, not every possible WASI build.

## First point of incompatibility

1. The unmodified archived library ZIP does not contain `pyscf` at all.
2. For authentic Python source supplied on this exact profile, the first
   independently evidenced missing dependency is `h5py`, imported eagerly
   at [misc.py:39](https://github.com/pyscf/pyscf/blob/acfb757507f6697074cba1999da5376965d3f2d2/pyscf/lib/misc.py#L36-L41).
   This is still a static PySCF finding, not an observed PySCF traceback.
3. The public initializer reaches `lib/numpy_helper.py:23 import ctypes`.
   The initially suspected `_ctypes` import blocker is **not** the first
   gate: the archived library deliberately replaces stock `ctypes` with
   a names-only stand-in. The compiled `PyInit__ctypes` is indeed absent,
   but the stand-in provides symbols, plus `cdll`, `CDLL`, and
   `POINTER` names. A separate original QuTiP startup probe passed its
   own `from ctypes import cdll, CDLL` on this profile. The probe verifies
   both the stand-in source recipe and the exact archived bytecode hashes.
4. The [libnp_helper C target](https://github.com/pyscf/pyscf/blob/acfb757507f6697074cba1999da5376965d3f2d2/pyscf/lib/np_helper/CMakeLists.txt#L15-L21)
   is a shared BLAS-linked object. `numpy_helper.py:38`
   invokes the [native load route](https://github.com/pyscf/pyscf/blob/acfb757507f6697074cba1999da5376965d3f2d2/pyscf/lib/misc.py#L94-L106)
   via NumPy to `ctypes.cdll`. The packaged stand-in raises OSError for
   native CDLL loads; naming ctypes objects is not access to an ABI.
   `libnp_helper`, `libcgto` and `libcint` are absent. The exact Wasm
   exposes only WASI functions and contains the linked `dlopen not
   implemented` and `dlsym not implemented` strings. Static disassembly
   verifies the pinned WASI SDK symbols return null. The later libcgto
   target depends on libcint and np_helper.

The [official published 2.8.0 wheels](https://pypi.org/project/pyscf/2.8.0/#files)
are desktop-platform artifacts, not a wasm32-wasip1 binary delivery route.
Copying a native wheel, an extra Python ZIP, or the earlier `lx_cg` slice
does not supply the missing native ABI. Before claiming genuine public
support, provide a supported WASI design for `_ctypes`, h5py/HDF5 and the
actual helper/integral backend, then run a pinned top-level import and a
new chemically meaningful fixed workflow. No bypass, dynamic loader change,
or backend activation is part of this receipt.

## Reproduce

The probe parses the original Git text, standard-library ZIP, two GNU ar
symbol indexes and Wasm file headers as data. It uses Python 3.11+ standard
library only. It never imports PySCF, starts a guest, or links native objects.
The second argument is the archived preflight folder containing
`research-integrated-scipy.zip.gz`, the original metered Wasm and its pinned
`upstream-src/build` tree; the third holds `site-wasi-runtime.mjs`.

```sh
python3 -BI probe.py "$PYSCF_CHECKOUT" "$ARCHIVED_PREFLIGHT" "$ARCHIVED_WASI_RUNTIME" > static-readback.json
cmp static-readback.json static-receipt.json
```

Use a clean, LF-preserving checkout of the cited tag. Only the diagnostic
script, report, and metadata receipt are distributed here.
