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
2. Providing the authentic Python package would not resolve the first native
   dependency. The public [package initializer](https://github.com/pyscf/pyscf/blob/acfb757507f6697074cba1999da5376965d3f2d2/pyscf/__init__.py#L85-L100)
   imports `pyscf.lib` at line 97;
   [lib initialization](https://github.com/pyscf/pyscf/blob/acfb757507f6697074cba1999da5376965d3f2d2/pyscf/lib/__init__.py#L22-L35)
   loads `numpy_helper` at line 24. Its first
   [eager `ctypes` import](https://github.com/pyscf/pyscf/blob/acfb757507f6697074cba1999da5376965d3f2d2/pyscf/lib/numpy_helper.py#L23-L39)
   reaches CPython's native `_ctypes`. The stdlib Python wrapper is bundled,
   but the exact build has no compiled `PyInit__ctypes` or built-in
   registration and no packaged extension. The empty `lib-dynload` mount
   supplies no replacement. This is the first native gate identified by
   the pinned source and archive, not an observed exception from running PySCF.
3. Even if that gate were addressed, `misc.py:39` imports required `h5py`,
   absent from this ZIP. Next the [native helper](https://github.com/pyscf/pyscf/blob/acfb757507f6697074cba1999da5376965d3f2d2/pyscf/lib/np_helper/CMakeLists.txt#L15-L21)
   is a shared BLAS-linked C target, loaded eagerly by
   `numpy_helper.py:38`. The [actual loader](https://github.com/pyscf/pyscf/blob/acfb757507f6697074cba1999da5376965d3f2d2/pyscf/lib/misc.py#L94-L106)
   delegates through NumPy to `ctypes.cdll`, or raises ImportError when
   `ctypes` is unavailable. Archive members `libnp_helper`, `libcgto`
   and `libcint` are absent. The exact Wasm has only WASI function imports
   and contains the linked `dlopen not implemented` / `dlsym not
   implemented` strings. The pinned WASI SDK provides these symbols as
   stubs: static disassembly of its `libdl.a` shows a null return in both
   functions. The later `libcgto` target links both libcint and np_helper.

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
