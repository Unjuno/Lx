# Offline LX: typed ARFF dataset interchange and split diagnostics

An ordinary LX project reads a genuine dense ARFF dataset of labeled instrument observations. It reports coverage and exact integer first and second moments for each dataset split and observed class, without treating unknown labels as a real class or conflating a missing measurement with zero. It returns another dense ARFF with explicit domains, typed fields and reproducible bytes.

## Genuine parser and narrow WASI adaptation

`original_arff.py` is the unchanged upstream SciPy 1.18.1 `scipy/io/arff/_arffread.py` from sdist SHA-256 `52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307`, original module SHA-256 `e146416605af0146340f2a0cbe3e866f0315727e987f3040b090d5f0861e9004`. The license is included. `adapt.py` pins the original and removes only the ctypes import and the accompanying global, huge CSV field limit mutation. Everything else in the parser stays upstream; the project enforces a 64-byte data-line limit up front and does not enable more permissions. Resulting adapted module SHA `924281a6b06b1b74a1cad51645c379fcfce9cebf7e974c269a987ea2e160e3e9`. It is imported directly as `stream_arff`; the result writer is an LX-specific deterministic serializer for this small admitted schema, not stock SciPy's writer.

## Bounds and typed semantics

- Canonical ASCII/LF dense input only, up to 8,192 bytes, 1–256 rows (<65 bytes each). Fixed `instrument_validation` relation, split domain `{probe,train}`, ordered class domain `{fault,nominal,calibration}`, numeric reading restricted to integers with absolute value ≤1,000,000 and `?` as missing. Nominal class `?` is reported in a separate bucket without extending the stated class domain. Unknown split/label values, alternative relation/layout, strings, dates, sparse ARFF and quotes are not accepted in this profile. No claim of general ARFF, WEKA runtime, full SciPy, or live Sites compatibility.
- For each split and class domain member plus unlabeled, output row count, valid count, missing count, sum and sum of squares. A group with no valid measurements has unknown sums `?`; sampled zeros or cancelling signs have numeric zero. Empty groups remain represented, distinguishable from all-missing nonempty groups. Ordered nominal definitions and output rows are stable. Output is wrapped losslessly as Base64 and rejected before stdout if exceeding the unchanged 4,000-byte cap (newline included).
- Original WAV/Fortran/NetCDF/Excel coverage is separate; this profile is only typed dataset interchange and no fitting/training.

## Reproduce / verify

`python3 -B adapt.py` reproduces the adapter. `python3 -B fixture.py` regenerates the synthetic native `input.arff`. `python3 -B host_checks.py` checks 38 varied cases, 4,865 input rows and 13 refusals. `python3 -B pack.py project.zip` builds the ordinary project ZIP (inert ARFF encoded under `source.txt`); `python3 -B -c 'from job import run;run("project.zip")'` gives the host reference. Run `python3 -IB oracle.py < result.json` against the regenerated pinned input for independent lexical/types, count and integer moment checks with no SciPy, NumPy or CSV parser imports. An unmodified desktop SciPy parser is a second interoperability check: `python3 -IB native_readback.py < result.json`.

Reconstruct the unchanged runtime in the [pandas observation profile](../pandas-utc-observation-csv/) and compare all runtime and project pins with `preflight.json`. `python3 -B gate.py STAGING` performs admission only (zero instances). Exact guest launch requires the original caps and a fresh start/terminal journal; do not replay an unresolved start. No Sites change.

## Observed offline run

One exact admitted guest exited cleanly without trap or stderr after 1.779094 s using 133,367,525 / 650,000,000 fuel, under 96 MiB memory admission cap. For 12 input rows the native 444-byte ARFF output contains 8 rows / 56 fields and SHA-256 `87f6ace5c89923e1bbe49d6e33142e97fbb9e343973a316348aa9e68d095a343`. Original linked start and terminal are under `receipts/`. The exact stdout equals the host reference. Independent grammar/moment verification and unmodified desktop SciPy re-read the same guest bytes without launching another guest; see `guest-oracle.json` and `guest-native.json`.
