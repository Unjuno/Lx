# Offline LX: IDL SAVE structured data to typed NumPy NPZ

An ordinary LX project migrates a real uncompressed legacy IDL SAVE structure to native compressed, pickle-free NumPy NPZ. It preserves Int16, Float32, Complex64 and fixed-width ASCII arrays and derives exact squared amplitudes on a supported complex quarter-unit grid. This is a narrow, audited template, not arbitrary SAV compatibility.

## Sources and scope

- Original SciPy 1.18.1 scipy/io/_idl.py SHA-256 3718a06c360c1da8b8b9afc195ffe0706d94e895632d90529dcd1ffcfa580aa1; fixture scipy/io/tests/data/struct_arrays.sav SHA-256 4f31fe19fd0981b3ff3a078a61b57c65b257bd6b7555eb5d52be82ff38949738. Both from original sdist SHA-256 52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307. SciPy BSD license included.
- adapt.py changes one opening statement to accept an owned binary stream, without changing the upstream parser; resulting SHA-256 479d380d93188640a4679d777681568cdad78b21fa8fe71b68d60f8c4d77cc92. The job calls the actual readsav parser. No replacement SciPy package.
- Input must match the exact 2580-byte uncompressed STRUCT_ARRAYS record layout, checked by masking audited numeric/string payload slots and pinning all remaining bytes. The job rejects unexpected record pointers/offsets, descriptor changes, compressed or arbitrary SAV formats, nonprintable labels and nonfinite floats. Complex components must be finite, bounded and on a quarter-grid.
- NPZ output preserves big-endian numeric field bytes, shapes, and A/B/C/D order; D is converted from a source object field into fixed ASCII width with no objects/pickle. Powers are integer sixteenths. The schema array describes this migration, not a lossless copy of all legacy header metadata. Output JSON must fit unchanged stdout cap, including Base64. No deployment or Sites changes.

## Reproduce and check

1. Extract the exact fixture with `tar -xOf scipy-1.18.1.tar.gz scipy-1.18.1/scipy/io/tests/data/struct_arrays.sav > original.sav` and copy it to `input.sav`. No binary files are committed.
2. On a desktop with SciPy and NumPy, `python3 -B host_checks.py` independently checks 40 data-only variants / 480 fields, 15 refusals, and fixture agreement with stock SciPy. `python3 -B pack.py project.zip` deterministically produces the ordinary project containing the original BSD license and inert Base64-encoded source data.
3. Compare the existing runtime files with [the pandas profile](../pandas-utc-observation-csv/) and the exact pins in `preflight.json`, then `python3 -B gate.py STAGING` for zero guest instances. A real launch requires explicit slot allocation and a fresh start/terminal journal with original caps; never replay unresolved runs.
4. Use `python3 -IB oracle.py < result.json` beside the regenerated input. This independent stdlib-only checker verifies sequential IDL record boundaries, source field bytes, actual ZIP CRC, NPY types/order/payloads and Fraction-based squared amplitudes. Genuine NumPy can independently load the resulting NPZ with `allow_pickle=False`.

## Observed offline result

One admitted ordinary wrapper guest exited 0 with no trap/stderr; 1.251324 s, 137,716,795 / 650,000,000 fuel and a 96 MiB admission cap. The native 1173-byte NPZ SHA-256 is `365b3ad0b277ce0fb4921b656f4b259fe0b6ad061098052607cef1c8e5db8562`; exact stdout equals the host reference. The original linked start and terminal are under `receipts/`, with same-guest independent stdlib verification and stock SciPy/NumPy interoperability verified in `guest-oracle.json` and `guest-native.json`. These host checks do not start another guest.
