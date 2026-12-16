# Offline LX: numeric MATLAB Level-4 calibration interchange

An ordinary LX job reads actual numeric MATLAB Level-4 records and writes standalone native Level-4 output. It keeps signed Int16 tags and column ordering, multiplies a captured Complex64 signal by a per-column Float32 gain and produces a Float64 energy summary. Both input byte orders are accepted in this narrow numeric schema; output is explicitly little-endian. The pinned original fixture uses big-endian payload to exercise this difference.

## Upstream implementation and scope

- Exact official SciPy 1.18.1 source archive SHA-256 `52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307`; original MATLAB `_mio4.py` SHA-256 `5bd15a17baf285b4f5d131201dcba8bd9926ef0db3214ded0ed9dbe602256254`, `_miobase.py` and `_byteordercodes.py` retained with the SciPy BSD license.
- The pinned WASI runtime does not include native Cython `_mio_utils`. `adapt.py` replaces only its import in the locally named `lxlevel4` module with two explicitly refusing functions for optional string conversion and dimension squeezing. No stubs mimic those outputs. Output adapted source SHA-256 `28d956400e51fab5eb9e9b969e13edcba1746acfc456619689ffc7627ef1031d`. The original numeric `MatFile4Reader` and `MatFile4Writer` paths are otherwise unchanged and invoked directly with squeezing and chars-as-strings disabled. Not a general `scipy.io` install or MAT Level 5 support.
- Strict bounded records only: native Level-4 full numeric matrices `tags` Int16, `gain` Float32, `signal` Complex64, in order, with matrix dimensions up to 16×16 and 64 entries, maximum input 8192 bytes. Gain row width equals signal width, positive and finite at 1/4 grid ≤8. Complex signal components finite at 1/4 grid within ±512. Source records have validated signed header selectors, lengths, names and endian order before SciPy invocation. No strings, sparse storage, cells or others.
- Output uses ordered `tags`, `gain`, `signal_cal`, `energy` arrays Int16/Float32/Complex64/Float64. The actual serializer writes separate real and imaginary column-major planes. The Base64 JSON envelope is checked against the unchanged 4000-byte stdout cap; no live Sites changes.

## Reproduction

`python3 -B adapt.py` re-creates the source adapter. `python3 -B fixture.py` makes the known big-endian native source from independent stdlib `struct`. `python3 -B host_checks.py` checks 64 mixed-endian variants, 1084 complex signal cells and 12 invalid inputs. `python3 -B pack.py project.zip` generates the ordinary bundle deterministically with inert Base64 `source.txt`; host `python3 -B -c 'from job import run;run("project.zip")'` exercises the actual ZIP and output. The fixture produces a 204-byte output file and exact energies `85/64`, `325/16`, `105`.

Use `python3 -IB oracle.py < result.json` beside the regenerated input for independent `struct`/Fraction checking of numerical data, record order, endian type codes and both column-major planes. Run `python3 -IB native_readback.py < result.json` for independently installed original stock SciPy `loadmat`/`savemat(format="4")`; native re-encoding must match every returned byte.

The runtime comes from the unchanged [pandas profile](../pandas-utc-observation-csv/) and pins in `preflight.json`. `python3 -B gate.py STAGING` is zero-instance admission; runtime execution only after exact slot approval and durable fresh start/terminal under the original caps. Do not replay an unresolved start. No runtime binaries are included.

## Observed offline result

One exact admitted ordinary-wrapper guest passed (exit 0/no trap/no stderr). Runtime used 313,480,365/650,000,000 fuel in 3.288239 s, at a 96 MiB admission maximum. Original linked START and terminal are under `receipts/`. The independently verified native output consists of 204 bytes, SHA-256 `8ddfa788a9e2951873129adcecc846899a0b9a9fa7c6ca4f01b21daa3907900a`; exact stdout equals the host reference. `guest-oracle.json` recovers the signed/real/complex typed array bytes and exact energies, and stock SciPy's same-byte read/re-encode witness is `guest-native.json`. No second guest was run and no deployment was modified.
