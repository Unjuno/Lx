# Linux CPU engineering-v1

Independent, small reviewed-local-source engineering variant of `linux-cpu-v1`.
The 51-wheel base and 85-wheel science-plus installations and adapters are
unchanged. Do not merge their package directories or reuse a ledger across
builds. No hosted endpoint, unreviewed-source execution, or automatic routing.

## Environment and reproduction

45 pinned package wheels (13 directly requested packages: NumPy, SciPy and
11 additional engineering libraries). Of these, 23 exact pins are shared with
science-plus and 22 distributions are new. Across the separate science-plus
and engineering variants there are 107 distinct installed distributions;
this is not a count of certified APIs or a single combined installation.
Engineering wheel bytes: 157,680,038; installed: 501,422,451 B, 9,957 files.
Separate fixed pip bootstrap. SHA-256 pin and version checks, no sdists, new
private installation, no-index offline install, full installed tree hash.
The original base and science-plus pins may not be replaced by this closure.
The selected engineering package tree omits PyTorch and JAX; use the original
variants for those operations.

```sh
python3 dispatch/linux_cpu_engineering.py fetch --wheel-dir ./engineering-wheels --bootstrap-dir ./bootstrap
python3 dispatch/linux_cpu_engineering.py --home ./engineering-runtime prepare --wheel-dir ./engineering-wheels --bootstrap-dir ./bootstrap
python3 dispatch/linux_cpu_engineering.py --home ./engineering-runtime verify
python3 dispatch/linux_cpu_engineering.py --home ./engineering-runtime init ./engineering-runtime/jobs.db
```

The host and trust conditions are the existing [Linux CPU contract](README.md).
Explicit local reviewed source only; namespace separation and per-process
limits are defense in depth, not certification for hostile or multi-tenant
programs. Existing 90 s wall, 4 GiB per-process address-space, 60 s soft CPU,
64 MiB tmpfs, 16 MiB each input, 256 KiB each output, and 512-job retained
limits are unchanged. No aggregate process or RSS resource guarantee.
The box did not expose nvidia-smi or NVIDIA/AMD/render GPU device nodes in
this check; GPU execution has not been tested or implemented here.

The same base ledger schema is reused through a separate build identity.
An explicit [reviewed Portable Job](SCIENCE-PLUS.md) target can now use
`variant: engineering-v1` and `profile: linux-cpu-v1` with the actual origin
and build from `init`. A single named target and exact review digest remain
mandatory; the declared operations are not automatically certified. The
bridge still accepts only portable-size inputs (256 KiB each) and zero WASI
memory/scratch fields. No new runtime permissions, network calls, automatic
migration, fallback or remote dispatch. Use `linux_cpu.py result/export`
for read-only result retrieval from the selected DB.

## Actual synthetic scientific acceptance

Host Linux x86_64, CPython 3.12.3, glibc 2.39, AMD EPYC 9254, 4 visible logical
CPUs, clocks/other load unknown; sequential single-slot execution, one trial
per fixed scientific case. Final build:
`9a47052e3a499727df7d357fa0640141783bef7ecd82a08d653f46aacecb7e55`.
Lock `361720e343b9fb573cb2ba4fec670bec4bd813047eb1185334df4bfcfbdb8b63`;
installed tree `ead80dc27a1a830e4d47005ac6530c5165609676ed184fe4502bca719d4975a3`.

| Fixed workload | Measured behavior |
|---|---|
| scikit-fem P1 Poisson | unit square, homogeneous Dirichlet boundary, manufactured analytic solution sin(pi x) sin(pi y); 81, 289, 1089 DOFs; L2 errors 0.02113367133382839, 0.005377490066390039, 0.0013504396716634975; relative residuals below 1e-9 |
| PyAMG | 64x64 Poisson grid, all-ones reference solution, residual 4.677053207722027e-11, maximum error 8.981571042454561e-10 |
| meshio | triangle topology and temperature field roundtrip |
| control | first-order step response, max absolute error 3.3306690738754696e-16 |
| gmpy2 | 256-bit sqrt(2), residual below 2^-250; exact 201-bit integer |
| python-flint | exact determinant 3, rational sum 1/2, arb sqrt interval containment |
| netCDF4 | 3x4 compressed array, sum 66, byte values recovered |
| Rasterio | 4x4 GeoTIFF, EPSG:4326 and pixel centers, values preserved |
| statsmodels | intercept 1, slope 2, R-squared 1 |
| SALib | 2048 Sobol evaluations, first-order indices 0.1999781 / 0.8000224; absolute tolerance .04 |
| Dask | 100000 integer records, 13 chunks, sum 4999950000 (synchronous scheduler, not distributed) |
| reviewed Portable Job | JSON input -> scikit-fem assembly -> SciPy sparse solve -> meshio VTU field + metrics export, 81 DOFs, 128 triangles, L2 error .04226734266765678 |

For Poisson, the measured error reduction ratios are 3.9300 and 3.9820.
This is fixed manufactured-solution evidence, not a convergence theorem for
arbitrary PDEs, meshes, or boundary conditions. FEniCSx, PETSc, MPI, nonlinear
multiphysics, large-scale performance, GPU and unreviewed code are not certified.
The finite element and AMG computations are small synthetic numerical probes.
gmpy2 local_context deprecation and SALib pandas unique FutureWarning were
observed and retained in the logs. No full dependency vulnerability or license
audit is asserted.

12/12 actual scientific cases succeeded. Repeating identical requests and
recovering results creates zero additional jobs. The CLI portable plan/run
repeat and exported 2446-byte mesh matched the original bytes. The original
base build and 17 retained records, science-plus build and 9 retained records,
and selected old saved results were reopened and verified without execution.
All dispatcher unit/regression tests: 196; existing source overlay tests: 2;
new engineering unit cases: 6 (included). Standard-library contract subset:
103. L1 catalog remains unchanged.

```sh
python3 recovery/linux-cpu/verify_engineering.py --home ./engineering-runtime --state-dir ./engineering-acceptance
(cd dispatch && python3 -m unittest -v test_linux_cpu_engineering test_linux_cpu_science test_linux_cpu)
```

`verification-engineering.jsonl` contains exact manifests, output hashes,
measured metrics, stopped outcomes and warnings. Installation and fetch
records accompany it. Keep the original local environments; new source
and dependency identity is separate. No main merge, Site deployment or
changes to L1–L10, prior history, or existing runtime data occurred.
