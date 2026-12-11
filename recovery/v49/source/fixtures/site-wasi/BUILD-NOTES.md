# L1 WASI preflight (local only)
CPython 3.14.2 source (release tar.xz SHA-256 ce543ab854bc256b61b71e9b27f831ffd1bfd60a479d639f8be7f9757cf573e9), WASI SDK 24, wasi-snapshot-preview1, 64 MiB maximum guest memory, standard library files packed with ZIP_STORED (no zlib required). This bundle is not a Site deployment.
Prepare and run the two short canaries: `mkdir -p shim; tar -xzf bjorn3-browser_wasi_shim-0.4.2.tgz -C shim --strip-components=1; node wasi-shim-test.mjs python.wasm python314.zip 314`.
Expected: successful class/list-comprehension/statistics job stdout 6.5 exit 0; separate ordinary exception exit 1. No host path is preopened; guest has only the read-only in-memory stdlib zip. Socket imports reject. Harness is not a production isolation proof; it does not cap CPU instructions or output; third-party shim debug output and guest startup warning require cleanup before exposure. Existing npm wasm-metering rejected the built binary and yielded no validated instrumented output. Do not expose arbitrary input on L1 before confirming host restrictions, bounded execution and job recovery. Keep the existing Site's v12 CPython/NumPy route unchanged.

### Integrated CPython runner
CPython 3.15.2, NumPy 2.5.4, OpenBLAS 0.3.34, zlib 1.3.2, SymPy 1.14.0,
mpmath 1.3.0 and svgwrite 1.4.3. Static NumPy registration; no reactor host
bridge. WASI Preview 1 allowlist, instrumentation at loop/function entry,
and 96 MiB maximum guest linear memory. The old separate Pyodide profile remains.
`(cd fixtures/site-wasi && node test-metered.mjs)` exercises the metered binary.

### SciPy subset
SciPy 1.18.1 from the pinned official source; includes linalg, sparse, special
and their private dependencies. Reported operations are smoke-verified, not
a full SciPy compatibility claim. Existing 96 MiB and 650M fuel caps remain.
Compile QA checked 621 F2PY LAPACK/BLAS direct-call signatures. The selected
WASM uses Binaryen 133 with the source ABI's features, before applying the
same function/loop meter and stripping build metadata. SHA-256 of the upstream
Binaryen Node release: 3507aedecef25c46f2889530a7da304677e97122869274125f782b586cb508ab.

Numeric integration extends the subset with upstream QUADPACK and sampled-data
quadrature. L1 exports quad, quad_vec, fixed_quad, simpson and trapezoid from
scipy.integrate, plus solve_ivp (smoke-tested RK45 and LSODA). The
optimization subset exports root_scalar, brentq, bisect, fmin and fminbound.
No solve_bvp, general minimize, linprog or constrained optimization.

### Research wheel bundle
Pinned PyPI wheels and transitive dependencies listed in research-wheel-lock.json.
NetworkX: optional bzip2 is imported only on .bz2 I/O. Pint: default definitions
are read using Flexparser's package resource API. Platformdirs does not assume
getuid exists on WASI. No runtime downloads, disk cache or additional privilege.

Research batch 2 adds Autograd (NumPy), opt_einsum (NumPy), portion, and
sortedcontainers without source adaptations. Optional backend support is not implied.

Research batch 3 adds transforms3d and array-api-compat, with upstream wheel
hashes pinned. The checks cover angle/quaternion rotations and the NumPy namespace.

### SciPy signal windows
The pinned scipy 1.18.1 _windows.py is reused. Its scipy.fft imports move
inside the two implementations that need them and are not exported by L1.
Nine array-only windows are exposed; this is not scipy.signal in full or
scipy.fft. See scripts/pack-scipy-windows.py for source and input hashes.
No native modules or sandbox permissions changed.

### pandas 3.1.0 in command WASI
The static extension was linked using upstream wasi-python v0.1.7 step 50,
the existing NumPy/SciPy subset, and Binaryen v133 before metering. The
CPython 3.15.2 library data now lives at an immutable private-R2 content
address. Size and SHA-256 are checked for the compressed and expanded
objects. The runtime fingerprint incorporates this spec. A missing object
never starts the guest or loads a substitute. The executable stays a
deployment-time WASM module. C CSV/groupby is the supported acceptance
path; no mmap or parallel CSV in the WASI guest.

### Matplotlib Agg
The WASI CPython 3.15.2 build statically links Matplotlib 3.11.2, Pillow 13.0.0,
kiwisolver 1.5.1 and contourpy 1.4.0, using the pinned wasi-python v0.1.7
steps 37 and 55. Lower-level font and image libraries and exact notices are recorded
under notices. Retains NumPy, bounded SciPy and pandas. The ZIP's two content-addressed
parts are read in order; a separate object contains immutable mpl-data. Each decompressed
payload is limited and hash-checked before Python runs. No GUI, external TeX, shared
font cache or image download API is supplied.

### scikit-learn LinearRegression subset
scikit-learn 1.9.1 is compiled from the upstream PyPI source and pinned wasi-python
cross-configuration. Nine scikit-learn extension archives are statically linked;
no OpenMP runtime or new host ability. Only default dense LinearRegression
fit/predict is verified. KMeans, positive constraints, sparse fitting, score,
and other estimators are not verified. The NumPy-only import path does not eagerly
import pandas; the independently bundled pandas remains available. The two
segmented Python runtime objects are SHA-256 pinned, with total compressed and
expanded limits of 32 MiB. The existing font archive remains unchanged.

### Decision tree classifier subset
Seven additional official scikit-learn 1.9.1 Cython extensions provide tree
internals and a private quad-tree helper, with existing SciPy special-function
capsules. A small dense DecisionTreeClassifier fit/predict and previous dense
LinearRegression are verified locally. Public nearest-neighbor estimators and
other tree APIs are not promised. The pinned ZIP's first segment and existing
font object are reused byte-for-byte; only the ZIP tail changes.
