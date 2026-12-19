# Authentic tf2ss source-only candidate for public LX v59

This optional dependency subtest is separate from the original Control case.
It needs the existing public v59 restore (the #193 archive-smoke helper checks
its media pins) and an immutable source sidecar created from
[SciPy 1.18.1](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc).
It neither restores media nor changes an observed deployment.

    python3 -SIB candidate.py build PINNED_SCIPY_SOURCE NEW_SIDECAR.zip
    python3 -SIB candidate.py inspect NEW_SIDECAR.zip
    TF2SS_SEALED_SOURCE=PINNED_SCIPY_SOURCE python3 -SIB test_candidate.py -v
    node run.mjs VERIFIED_PUBLIC_V59_DIRECTORY NEW_SIDECAR.zip

Run these commands from this directory, using a previously restored public v59
and a local checkout of the exact upstream source.

The builder reads only four pinned Python sources and the unchanged SciPy
BSD-3-Clause license. Its one transformation moves the FFT import inside the
existing freqz FFT branch. The original tf2ss and normalize implementations
are byte-preserved. Inspection reverses the transformation and rechecks all
five original Git blob IDs. The fixed stored ZIP has no native modules.
Its 243,459 bytes have SHA-256
fd0ce24143f86bac3dc04bfa1a66b4e160e727ede36ff31a6a67cf9c9aa92267.

In one genuine v59 guest, the read-only sidecar adds one test-local public
export to the original scipy.signal package. It checks the original
windows-only initializer and existing windows identity, does not shadow any
existing signal modules, and imports tf2ss as the authentic upstream object.
The standard-library verifier checks old coefficients [1]/[1,1] and a changed
case [-2]/[3,6], with an independent exact state-space reference. An expected
import or execution failure stays visible in the terminal receipt and fails
the command. No proxy mathematics, placeholder packages, or retries.

This is not an unmodified v59 tf2ss claim, a Control pass, a new legacy
science case, or hosted evidence. It does not register StateSpace,
TransferFunction or any FITPACK/Dierckx API. These still require separately
verified compatible native objects and an interpolation closure.

## Native follow-on, not part of this candidate

Genuine splprep/splev use the SciPy _fitpack C extension; make_interp_spline
uses _dierckx and banded LAPACK. A previous local LX QuTiP profile's
[recipe](../../qutip-rebuild-kit/prepare.py) records the original static
_fitpack/_dierckx/_ppoly and lib__fitpack.a / g77 ABI wrapper link inputs on
CPython 3.15.2 wasm32-wasip1 and WASI SDK 34. That recipe requires a
retained authenticated workbench and a 316-input inventory digest; its
separate guest is not proof on v59. A published
[wasi-python 0.1.7 build](https://github.com/ClayGendron/wasiverse/blob/7fbabcec286837441dfa7a4ea160ee4bba7777b8/docs/reference/artifacts.md)
uses the same listed package versions but ships a static reactor and its
matched bytecode, not transplantable WASI command archives. If the exact
retained objects do not exist, first obtain a single approved WASI
build workbench with matching CPython/NumPy C API, LAPACK, static import
registration, LX command linker and meter. Do not replace the missing
implementations, loosen caps, or report the old release as fixed.
