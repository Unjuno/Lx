# Offline LX: typed Einops ragged tensor interchange

An ordinary LX job packs variable-length synchronized sensor segments with genuine Einops 0.8.2 backed by NumPy. It preserves named channel order, timestamps and signed Int16 input values, without conflating numeric zero, missing cells, all-missing channels or empty segments. It unpacks before per-channel statistics; no intervening metadata operation can silently reorder or mix segments.

## Scope

- Bounded UTF-8 JSON, measurements in micrometers, exactly three ordered short ASCII channel labels and 1–5 ordered variable-length segments, up to 64 total frames, unsigned Int32 start times and fixed 50-microsecond sample interval. Null is missing; integer zero can be valid. Reject overflow, malformed arrays, Boolean values instead of ints, duplicate labels/keys, alternate unit and more rows. Maximum encoded JSON output remains 4,000 bytes, so some valid inputs outside the small tested fixture can still be refused at serialization.
- `einops.pack`/`unpack` preserve lengths and raw tensors, `rearrange` gives channel-first calculation shape, and `reduce` computes valid sums/counts. Zero is used as a byte placeholder for missing values; UInt8-compatible NPY Boolean mask disambiguates. Real compressed NPZ carries ten typed arrays: Int16 values, bool mask, UInt16 lengths, UInt32 start timestamps, fixed-width ASCII segment/channel names and units, UInt32 interval, Int64 sums, and UInt16 valid counts. `allow_pickle=False` on verification. No reliance on pickle, safetensors or a torch backend.
- `provenance.py` verifies all 17 archived Einops Python source modules against already-local official wheel 0.8.2 and its RECORD. Verbatim package source; original runtime unchanged. The job checks the genuine pinned package path when running in WASI.

## Reproduction and independent readback

Run `python3 -B host_checks.py` with the pinned Einops wheel available on `PYTHONPATH`: 41 host variants, 467 frames, 1,401 exact value/mask pairs and 12 malformed-input refusals. Run `python3 -B pack.py project.zip` to regenerate the ordinary ZIP, and verify the pinned runtime files using `preflight.json` and `python3 -B gate.py STAGING` for zero-instance admission. Existing runtime file recovery: [pandas profile](../pandas-utc-observation-csv/). Launch only if the sole slot is allocated with unchanged caps and a separate start/terminal journal. Never replay an unresolved launch.

`python3 -IB oracle.py < result.json` beside `sensors.json` checks ZIP CRC and all ten exact NPY header types, numeric/Boolean payloads, physical unit and ordering with Python stdlib only, independently recomputing sums/counts and mathematical zero/missing effects.

## Observed offline result

One exact ordinary-wrapper guest passed: 1.685448 s, 138,034,595 / 650,000,000 fuel, no trap or stderr and exit 0 under the 96 MiB admission cap. Native NPZ output is 2,014 bytes, SHA-256 `08d39f607f3f63b7dd49f5d5b59916dfbda1d122896c470128f2556335a7f026` and the full stdout matches the host. Segment order B/Z/A/K, lengths [3,0,2,1]; channel order ref/axial/radial; exactly 18 value/mask pairs including 4 measured zeros and 6 missing readings. Independent same-guest readback, exact start and terminal retained. No additional guest, binary artifacts or Sites changes.
