# PySCF spin–orbit and ASE elasticity components

One archived **local, offline WASI** guest executes two independent scientific
fixtures using unmodified upstream numerical source and NumPy 2.5.4.
This is not evidence for production LX/L1, whole-package imports, generic
WASI native extensions, PySCF's GTO/libcint/SCF APIs, or atoms/EMT/material
calibration in ASE. The existing examples
[H₂ RHF](../../../examples/wasi_rhf_h2.py) and
[Cu EMT](../../../examples/wasi_ase_cu_emt.py) are unchanged.

| Fixed workload | Independent reference | Guest |
| --- | --- | --- |
| `cg_spin` on ℓ=2, s=1/2 (ℏ=1) | Direct Lz·Sz and ladder operators in the uncoupled basis | 111 checks; max absolute error 2.22e−16, tolerance 1e−12 |
| `get_elasticity_tensor` and four Voigt conversions | Exact Lamé tensor, stresses and energy for a synthetic Hookean cell | 89 checks; exact, zero tolerance |

For the first case, order the 10 product states by increasing m from −2
to +2 and ↑ then ↓. Order the coupled states by j = 3/2 then 5/2 and
increasing mⱼ. Upstream `cg_spin` supplies the allowed entries of C.
The fixture verifies the 10 × 10 operator C diag(−3/2 four times,
+1 six times) Cᵀ, the spectrum assigned by angular momentum algebra and
the maximum absolute entry of CᵀC−I. Independently, the diagonal is
±m/2 and |m,↑⟩ couples to |m+1,↓⟩ with √(6−m(m+1))/2.

In the second case, the synthetic disposable cell implements `cell`,
`set_cell` and `get_stress`. Use λ=2, μ=3 in consistent stress units and
±1/1024 strain perturbations (18 stress calls). The expected 81 entries are
Cₖₗᵢⱼ = 2δᵢⱼδₖₗ + 3(δᵢₖδⱼₗ + δᵢₗδⱼₖ).
The engineering shear strain (1,−2,3,4,−1,2)/64 in xx, yy, zz, yz, xz, xy
order produces stress (10,−8,22,12,−3,6)/64 and energy per reference
volume 155/8192. The exact binary-expressible test case checks finite
differences and conversion conventions; it is not an atomistic prediction.

## Evidence and limits

The archived CPython 3.15.2 sparse profile returned exit 0, observed stop
and empty stderr. The single invocation was 1.106 s and 98,825,974 fuel.
Its caps were 220M fuel, 96 MiB WASM linear memory, and 4,000/2,000
stdout/stderr bytes. Those are limits, not peak usage or Sites measurements.
The runner mounts two separately pinned, read-only ZIPs. No hosted transfer,
network interaction in the guest, GPU, or package install took place.

- [Attempt](components-attempt.json): `db9d6d9cebb76c66855825304bfaf0e37cad0e022e1944a3ae43a820a887fd87`
- [Terminal](components-terminal.json): `6461cacadf3fddf6391f751f029552137ae7c2a6003e4dd754be8988f081ed57`
- Guest stdout: 1,134 bytes, SHA-256 `514ba5a1f6d084993a931737743afcdc97d410cba839a7bda2bb61455e571bf4`
- Host stdout (NumPy 2.3.5): 1,132 bytes, SHA-256 `86954a1b21cdbafc51794b37fe796df4cc33c35aab1f700b40453460d6d586b3`. Host and WASI serializations differ at rounding scale; both pass the independent numerical oracles.

`python3 -BI verify.py` checks identities, terminal, both oracles and
211 deliberately invalid records without launching a guest or using NumPy.

## Exact source and reproduction

- PySCF 2.8.0: [pyscf/symm/cg.py](https://github.com/pyscf/pyscf/blob/acfb757507f6697074cba1999da5376965d3f2d2/pyscf/symm/cg.py),
  Git blob `1db33b67cd95b6edeaf2b8d90068d0c15c865597`.
  The recipe verifies and adds the original Apache-2.0 LICENSE and NOTICE.
  The isolated `lx_cg` ZIP is 16,889 bytes
  (`1f174fe23c3f6a285cf577e910db099a21db9943d3103c0bcacae28827911b48`).
- ASE: [ase/stress.py](https://github.com/chem-is-try/ase/blob/ed496b022f8da05a6a2558d592d4ebce383e24ae/ase/stress.py)
  is 3,264 bytes in this mirror and identical to the individual file
  pinned in the [ASE 3.25.0 wheel closure](../../../examples/ase-cu-closure.json):
  `bfab1407063532c1247dcbce9198a8b7190d396afd04618dd090d44aa68342cb`.
  The mirror is not the 3.25.0 wheel. The recipe verifies both file identities
  and includes the mirror's LICENSE, COPYING and COPYING.LESSER.
  The isolated `lx_ase` ZIP is 49,021 bytes
  (`9ec4a84ec43a9156e867f61e69d2f1e0ee0f3902833ef7a9037211b885c9ebf3`).

Use LF-preserving checkouts of those commits. Upstream code and runtime
archives are not redistributed here. Run from this directory:

```sh
python3 -BI build_pyscf_slice.py "$PYSCF_CHECKOUT" "$PYSCF_ZIP"
python3 -BI build_ase_slice.py "$ASE_MIRROR_CHECKOUT" "$ASE_ZIP"
# Host validation needs NumPy; receipt readback above does not.
python3 -BI fixed_components.py "$PYSCF_ZIP" "$ASE_ZIP" | python3 -BI oracle.py
# Explicit new local invocation only; requires Node 24 and the pinned archive pair.
node run_once.mjs "$ARCHIVED_WASI_RUNTIME" "$ARCHIVED_SPARSE_PROFILE" "$PYSCF_ZIP" "$ASE_ZIP" "$JOURNAL"
```

`$JOURNAL` must be a dedicated existing directory. The runner refuses any
previous attempt or terminal. Never use a different journal to replay an
unresolved invocation. A saved receipt can be audited without the runtime,
but does not independently establish a separate guest execution.
