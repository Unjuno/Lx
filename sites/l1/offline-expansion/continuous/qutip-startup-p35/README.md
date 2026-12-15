# Genuine QuTiP 5.2.0 public import boundary

**Qobj has not been executed and the package has not passed.** These are
offline diagnostics for the pinned archived LX WASI sparse profile. The
earlier authentic isolated numerical component tests are unaffected.

## Why the first probe changed the diagnosis

The first probe mounted the exact upstream [package initializer](https://github.com/qutip/qutip/blob/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077/qutip/__init__.py)
and [settings](https://github.com/qutip/qutip/blob/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077/qutip/settings.py),
plus the upstream BSD license. It was deliberately incomplete.
The original settings successfully imported `ctypes.cdll` and `CDLL`.
The donor has a packaged names-only shim; that does **not** provide native
CDLL operations. The attempt actually stopped on `qutip.version` at
initializer line 6 because the initial fixture omitted build-generated
release metadata. The initial oracle expected `_ctypes` and correctly
rejected the mismatch. This was a **fixture stop**, not a QuTiP dependency
failure, and the journal was not replayed.

The distinct release prefix supplies `qutip/version.py` from the original
[VERSION](https://github.com/qutip/qutip/blob/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077/VERSION)
and [stable-release generator](https://github.com/qutip/qutip/blob/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077/setup.py#L187-L201)
and includes unmodified core startup/data-layer source. The builder pins every
original component by exact Git blob ID and recreates just the generator's
metadata output, without executing setup.py. It does not make the prefix a
full QuTiP distribution.

The release-prefix guest **observed `ModuleNotFoundError: scipy.interpolate`**
from [coefficient.py:7](https://github.com/qutip/qutip/blob/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077/qutip/core/coefficient.py#L4-L8),
after the original initializer line 33 and core initializer line 2.
It verified loaded version 5.2.0. The optional Matplotlib import was missing
and produced a captured warning; this did not stop the import sequence.
The diagnostic exited 0 because it captured and checked this real block,
not because QuTiP loaded successfully.

- Original release-prefix source ZIP: 52,901 bytes,
  `ff1729120496ed7ae2c1bed7ea45a71993b9069b7bb4f04bc30691100ad0b624`.
- [Attempt](qobj-release-attempt.json): `591db20095ad8b78f7fa049e7c03aa7e4300309b030c23cf3d4b49abd8b4f1df`.
- [Terminal](qobj-release-terminal.json): `05529c49e5fbe44427135389f314ee3ed5d1780ad2d5b20d0b335183da0cc7da`.
- Guest stdout: 379 bytes, SHA-256 `a14db6de76a6b8d09a9660e4266d30ff1d0344fa479fc859fab3397292f8c0fe`.
- One observed clean guest stop, 1.342 seconds, 156,767,506/520M fuel
  and 96 MiB linear-memory ceiling (not peak). No stderr, hosted data
  transfer, or guest replay.
- Separate P27 refutation receipt SHA-256:
  `1892b21a0ca3efe2dfe82b32847cbe677c6b0212572b2b5882959f9d77eeab32`.

## Path to a genuine dense Qobj operation

The archived source build retains SciPy 1.18.1 wasm32 static archives for
`_dierckx`, `_fitpack`, `_interpnd`, `_ppoly` and `_rgi_cython`.
They have an ar header despite the staging `.so` suffix; they are **not**
loadable Wasm side modules and are not registered in the tested artifact.
Adding actual interpolation means statically registering the genuine
compiled modules and providing their Python and transitive dependencies.
In particular, the original `_bsplines.py` imports
`scipy.optimize.minimize_scalar` and top-level interpolation also imports
`scipy.spatial.KDTree`. These packages are not in this donor. The older
partial optimize bundles export `fminbound`, not `minimize_scalar`.
A stub must not be passed off as the genuine interpolation API.

The host release prefix with a local isolated Matplotlib cache passed
version and SciPy interpolation, then stopped when
`qutip.core.data` tried to import compiled `dense` absent from this
prefix. This is a host-only diagnosis, not a native QuTiP/Qobj pass.
Even after SciPy is addressed, genuine QuTiP needs its compiled Cython
data layer, including the original `Data`/`Dense` implementation and
matrix dispatch tied to the actual SciPy Cython BLAS API. The public
[Qobj construction and math](https://github.com/qutip/qutip/blob/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077/qutip/core/qobj.py)
call that implementation, not an independent NumPy stand-in.

`qobj_next.py` is the next genuine API acceptance test. It pins the
Qobj source blob, requires actual Dense, then checks shape, dimensions,
Hermiticity, trace 24 and the complete complex Gram matrix
`[[14, 3+i], [3−i, 10]]` from `A.dag() @ A`. Only its independent
host `--oracle-only` mode has been verified. The full test remains pending
a genuinely compatible QuTiP build.

## Local reproduction

`python3 -BI verify.py` checks the pinned observed blocker, rejects six
incorrect reports, and does not start a guest.

The builders read the pinned original tag and include its BSD license.
No upstream code or runtime binary is redistributed here.

```sh
python3 -BI build_release_prefix.py "$QUTIP_CHECKOUT" "$JOURNAL/project.zip"
node run_once.mjs "$ARCHIVED_WASI_RUNTIME" "$ARCHIVED_SPARSE_PROFILE" "$JOURNAL"
python3 -BI qobj_next.py --oracle-only
```

Run a new guest only with explicit authorization and no unresolved prior
attempt; the journal refuses replay. The runtime and source prefix are
both placed in local read-only mounts.
