# CI-only genuine PyWavelets 1.8.0 object candidate

The ordinary opt-in GitHub Actions workflow uses an Ubuntu x86-64 standard
runner with a 15-minute timeout. Apply the lx-pywt-native-ci label once on the
reviewed PR (or dispatch after merge). No automatic rerun on synchronization,
no secret, no external runner, no Sites operation, no AI step. This candidate
has not run in Actions; do not report an object, import, or fixture result
until the job shows it.

The job selects eight checked public archives/wheels. SDK 34 is about 183 MB
and the existing pinned host CPython archive is about 79 MB; NumPy sdist about
21 MB, plus CPython source, Cython/Ninja/pkgconf and the 3.9 MB PyWavelets
sdist. Total archive downloads are capped at 350 MiB for one run; the
separate depth-one wasiverse Git checkout is not counted in that cap.
Do not add duplicate downloads or a fallback ABI. Replay is not automatic.
Use without --plan only in the authorized GitHub CI run.

The pure plan uses the existing scipy-highs-milp public download lock and
the exact wasiverse commit. The build calls the official CPython
configure-host subcommand and target sysconfig generation with the pinned
build-Python; it never builds or runs a WASI Python interpreter. The original
wasiverse NumPy cross file is used for the Meson configuration and the
header generator targets only. The no-BLAS setting omits all BLAS work
entirely: no NumPy binary is compiled or substituted. Both generated header
identities must match qutip-compact/inputs.json byte-for-byte, otherwise the
job stops before Cython. Neither SciPy nor OpenBLAS is acquired.

Then the unchanged upstream _pywt.pyx undergoes Cython generation and one
wasm32-wasip1 compile. The dependency file must contain the verified target
Python and NumPy headers and no host headers; the object must be relocatable
and export one strong PyInit__pywt initializer. A success is only this first
object. _dwt/_cwt Cython callers, the actual kernel objects, CPython static
registration, a meter-checked original periodization fixture, and saved
result recovery are still separate. CPython and Meson configure may compile/link their own feature probes; they do not run a target WASI interpreter or link PyWavelets. The scientific and site counters stay 0.
