# Stream small telemetry batches with toolz 1.2.0

Aggregate a bounded ASCII CSV stream by device without materializing all
parsed rows. `toolz.pipe` links admission and aggregation;
`partition_all` emits fixed-size chunks and the short tail; `reduceby`
reduces each chunk; `merge_with` combines the partials. `interpose`
generates a printable ordered set of device labels. The empty case
exercises the [official 1.2.0 fix][release] for `interpose(separator, [])`
semantics: no separators or labels and no `StopIteration`. No other
toolz API or larger streaming job was qualified.

## Fixed immutable input, not an installed wheel

The [legacy crosswalk][crosswalk] pins the official 1.2.0 wheel
(`890f820b1cb8152785aaf9386d8707770110809035800985ca65cb24ce1120ef`,
60,789 bytes). That wheel was **not used**; the older local L1 catalog's
`pipe` result used 1.0.0 and is distinct evidence.

This fixture selects the unmodified `toolz` Python source closure from
[upstream release commit][upstream]
`451af60dec590a6010e2babdbf391ea8f815122f`, 14 Python files plus the
BSD-3-Clause license. No synthetic distribution metadata is written;
`toolz.__version__` consults installed metadata and is not used here.
The immutable source-ZIP digest and actual import path identify what ran.
This does **not** demonstrate equality to or import from the official wheel.

From a reviewed local checkout of that exact upstream commit, build bytes
using the standard library only:

```sh
python3 -B build_toolz_zip.py PATH_TO_TOOLZ_SOURCE toolz120.zip
```

The lock verifies the individual Git blob and SHA-256 digests. The result
must have SHA-256
`f8f0f097c2be0793d53796d09e3495c9bfb111f0cd289ffdf7b1a5fa0bbca7bc`
and be 108,164 bytes. This parser and source closure are not preinstalled
and do not install packages or access the network. If a future authorized
Sites test is needed, pin this exact registered ZIP in the
`inputs.dependency_ids` execution manifest and confirm the optional
dependency path before evaluating the result. Don't infer its presence
from a version string or retry a stop-unknown request.

[release]: https://github.com/pytoolz/toolz/releases/tag/1.2.0
[upstream]: https://github.com/pytoolz/toolz/tree/451af60dec590a6010e2babdbf391ea8f815122f
[crosswalk]: https://github.com/Unjuno/Lx/blob/e74f3259/docs/lx-compatibility.json

## Independent assertions and bounds

The eight fixed records are split **3 + 3 + 2**. Per device
`(row count, total seconds, watt-seconds, peak watts)` is:

| Device | Rows | Seconds | Watt-seconds | Peak watts |
| --- | ---: | ---: | ---: | ---: |
| a | 3 | 11 | 100 | 20 |
| b | 3 | 7 | 31 | 12 |
| c | 2 | 10 | 41 | 5 |

Total energy is **172 W·s** over 28 seconds of summed records; this is
not wall-clock time or an estimate of instantaneous combined power.
Input limits: 4,096 ASCII bytes, exact three-column header, 64 complete
records and eight groups, integer watts 0–100,000 and duration 1–3,600 s.
Under these bounds per-record multiplication and the aggregate remain
exact integers. In particular 64 maximum readings give
**23,040,000,000 W·s**. Header-only input yields an empty summary, zero
watts is valid, and out-of-range or malformed input is rejected, not
silently clipped.

## Offline test evidence

- Host tests 4/4, including malformed input, eight and nine groups,
  header-only input, exact and short batches, 64/65 rows, reproducible
  ZIP, and changed upstream source rejection.
- One actual **archived local** CPython 3.15.2/WASI guest using a
  read-only legacy `/work/project.zip` and no plot use. Fuel cap
  160,000,000; measured 69,877,505. Exit 0, empty stderr. All 237 stdout
  bytes matched the independently prepared expected SHA-256
  `4456959c087172eb6f2948b9b0de739c2b26553bb91801bcc95c66d76f948569`.
  Program SHA `5b94c0570c1ab3052a66f38c60f5dbb0cbfdfd5758b6a387bc7fb5bf8681bea1`;
  invoked adapter SHA `62cc7b1df1fa30496496c505aed5ccd2c6570b3fe46a800251c3cc5ae53abf34`
  changes only the legacy mount bootstrap and path check.
- This did not contact Sites; current v71 import/registration, active
  transport and hosted performance are **not verified**.

Run the host test next to this file:

```sh
LX_TOOLZ_PINNED_SOURCE=PATH_TO_TOOLZ_SOURCE PYTHONPATH="$PWD/toolz120.zip" \
  python3 -B -m unittest -v test_toolz_streaming
```

Optional legacy guest replay, from a separately recovered, reviewed local
runtime with its normal shim files: the verifier independently checks the
loader/shim and compiled WASM/stdlib hashes before invoking any guest.
The historic instrumentation requires plot entries even when unused; the
adapter supplies placeholder entries only for this non-plot workload.
It also pins the dependency ZIP and both forms of fixture source.

```sh
timeout 22s node verify_legacy_wasi.mjs LEGACY_RUNTIME_DIR toolz120.zip
```
