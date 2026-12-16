# PySCF / libcint H₂ feasibility (source only)

No official archive was materialized here, no WASI binary was built or executed,
and no PySCF compatibility is established.

The legacy LX fixture at Unjuno/Lx eb36f74e482edd41fbb5911754a28160037a12a3
(recovery/linux-cpu/verify_science_plus.py) uses public PySCF RHF on H₂/STO-3G
at 0.74 Å, expected −1.1167593074 Eh. PySCF 2.8.0 is pinned to
acfb757507f6697074cba1999da5376965d3f2d2 (STO-3G file blob
3872f2b96504636679a6f3ad79bb15697ec6dbae); its libcint v6.1.1 pin is
f2331dfb3f95696d07b176fc285d9adcb6490956, tree
ec4bf64e38895847f4c739bad18f2659862f5631.

Run `node verify.mjs reference-only.jsonl` to check 84 independent analytic
Gaussian integral values: overlap, kinetic, nuclear attraction and electron
repulsion over 3 geometries. This reference is not a replacement for PySCF.
The independently derived 0.74 Å RHF total is −1.11675930739646 Eh.
Earlier host-only validation accepted the references and detected a +0.001
electron-repulsion error.

Where GitHub source downloads are explicitly supported, use the
[official exact tarball](https://github.com/sunqm/libcint/archive/f2331dfb3f95696d07b176fc285d9adcb6490956.tar.gz)
or [pinned source tree](https://github.com/sunqm/libcint/tree/f2331dfb3f95696d07b176fc285d9adcb6490956).
For an authorized local archive, use `python verify_archive.py SOURCE.tar.gz`
before extraction. This pins all 133 Git blobs. The existing GitHub connector
rejected the tarball endpoint; no authorized Library archive was available.
The rejected terminal transfer was not retried or worked around.

The separate 70-file minimal build manifest omits only the nine optional
large polynomial-fit/F12 tables in the native-source closure. On a verified
checkout, use WASI SDK 34 p1 CMake with static linkage and disable
WITH_FORTRAN, WITH_CINT2_INTERFACE, WITH_POLYNOMIAL_FIT, WITH_F12 and QUADMATH
discovery. Link probe.c to the genuine libcint archive, with a 96 MiB memory
maximum. This recipe and the resulting ABI remain untested; build and admit
before a separately authorized numerical guest.

A genuine libcint probe is not a PySCF package pass. Retained WASI CPython has
_ctypes missing; the upstream path also needs cgto, cvhf, np_helper, eager
ao2mo, plus a no-checkpoint strategy for the h5py import and temporary file.
No Sites changes.
