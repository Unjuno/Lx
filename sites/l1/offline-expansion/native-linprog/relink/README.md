# LX SciPy linprog / new native-link wave (offline)

**Built and metered. Original LP still blocked. No production read, change, or run.**

This is a new isolated command derived from the exact archived LX CPython 3.15.2 / NumPy 2.5.4 baseline (metered 03ad477d…). It is not the older unmetered 0cc2… full-SciPy command and is not a deployed release. The original [legacy fixture](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L14) calls SciPy linprog [1,2], [−1,−1] ≤ −3, nonnegative, method highs; the unique optimum is (3,0), objective 3. The expected new runtime SciPy version is 1.18.1 and embedded HiGHS 1.12.0. No standalone highspy API was claimed.

## Verified build

- The original 133 package/init symbol mappings are unchanged. Added only SciPy _bglu_dense, _highspy._core and _highspy._highs_options. The thin libhighs index and each of 176 member objects are individually pinned.
- Native strict link: 162 archives, 18,087 weak names, 0 unreviewed, 0 stale; no unresolved symbol or signature warning. Unmetered raw 96,658,795 B SHA 8dfd1e252cd869c931dc70e5aa5caa0e1a3ab760211fafef9b2f7ce7328c115e; stripped 61,183,556 B SHA f0e567b8540a87de3f390e3c54515567d2cbe36ca0c162a0968e699bc5a57d4f. Neither was executed.
- Historical optional Binaryen -Oz timed out at 210 s. On the once-only no-optimization path the exact original LX WAT meter instrumented 64,357 functions and 103,619 loop headers. WABT validation and the local 64 MiB size check passed. Final WASM 58,690,444 B SHA f21e0d1d0ce6b40c1ffdb7c725009c1d747f3b1ff5dfd314b8d86a4e12e9604d.
- The actual verifier compared the candidate import/export lists against the exact archived baseline: identical. It checked one unshared memory, 640 initial pages, maximum 1,536 (96 MiB), no Wasm start section, and the explicit fuel export. Existing permissions were not changed.
- Python expanded ZIP 17,133,191 B SHA 83bf0c84bc7fcd23f26b7fc6cb35cb08490194ef91975382566252ce406d9634. Out of the 2,656 preceding files, 2,655 are unchanged; the only modification appends lazy genuine linprog and genuine OptimizeWarning exports to the curated optimize init. Added 10 upstream SciPy source files and 4 license notices.

## One real LX WASI attempt

The native preflight emitted that both SciPy HiGHS builtins and the existing fblas control were actually registered. The exact source SHA 0eb9ed06005d70de5be0b60075dd18ac760d2de6bb475d1657e8d30c00c96f50 stopped at import, **exit 1, not a resource exhaustion, 415,997,882 / 650,000,000 fuel, 5,894 ms measured guest wall time, no numerical output**. The first failed check was ModuleNotFoundError for scipy.fft. The genuine _linprog imports the older helper modules eagerly, even for highs; _linprog_ip → _linprog_util → _remove_redundancy → scipy.linalg.interpolative → the original native _decomp_interpolative init, which imports rfft/fft at line 116. An earlier verifier rejected an inaccurate estimated meter-count regex before a guest was ever instantiated. Its failure is logged separately. No guest replay.

## Next build delta, not yet tested

Use the actual [SciPy 1.18.1 statically built FFT implementation](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc/scipy/fft), **duccfft** (not earlier pocketfft API internals). Retained real WASI archives scipy/fft/_duccfft/pyduccfft SHA 68c7184ba9e3cb4d24ee31cec6f7f924fe21c8db60e4c38f5ef02dbc9449e565 and scipy/_lib/_uarray/_uarray SHA 68f18878120e4ab393fddf34a8fcdf7cb9da8539ac4790b22e6d5f1b2b6ad3cb are located beside the staged SciPy archives. The real FFT frontend imports its basic/real-transform/fftlog backends, scipy._lib.uarray and special loggamma / poch. Verify the genuine Python+native closure and preserve the same meter, ABI, limits, exact LP, and existing modules. No dependency shim, different solver, merely present import, or Linux/host fallback counts as success.

## Reproducible handoff

- The physical **metered** binary and Python ZIP are included as gzip artifacts, not a Site release. Inflate in an isolated directory and compare both expanded hashes above.
- relink.py takes the retained ml-wasi-preflight root and an existing empty staging dir. It requires original compile/link log, WASI SDK, registered archives and objects listed in its pins, and rewrites only its own C registry and output paths. Original scope verification remains required.
- pack.py takes the same paths and requires the isolated staging directory name lx-linprog-link-v2-20261215; it digest-checks baseline and official tar to generate the same guest ZIP.
- meter.sh records the initial bounded optimized attempt; it produced no opt.wasm. For the successful path use the pinned wasm-strip tool to generate linked.wasm from the isolated unmetered link, then use meter-direct.sh with the same arguments. The accepted path SHA-256 is in meter.log and its loader allowlist/validation must pass.
- verify_candidate_v2.mjs takes archived LX fixture/runtime dir, staging dir, and legacy_linprog.py. Its historical single guest receipt is lp-result-v2.log; it returns nonzero until the missing genuine dependency is repaired. Do not replay the already observed attempt merely to restate it.

The large WASM and Python gzip files listed here are pinned inputs or locally built outputs, not tracked in Git.
