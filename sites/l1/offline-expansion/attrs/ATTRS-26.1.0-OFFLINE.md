# Standalone attrs 26.1.0 fixture (offline only)

The fixture exercises `attrs.define`, nested `asdict`, immutable
`evolve`, and validation of a count in 1–64. The original count is 3;
a distinct object has count 7. A boolean, 65, and 0 are rejected.
This is not a validator for the sensor name or batch.

The source archive was built from the [exact official attrs source tag
commit](https://github.com/python-attrs/attrs/tree/7bfc49e9b22d5ba25b6e429524c3d49fee27cb36).
It contains 32 tracked package/license files plus one marked, locally
generated minimal distribution metadata file for version lookup. It is
**not the official PyPI wheel** or the old Affine/attrs dependency.
The historical wheel SHA-256 `c647aa4a12dfbad9333ca4e71fe62ddc36f4e63b2d260a37a8b83d2f043ac309`
was not reacquired or verified in this run. The official source/license
are retained unchanged. Deterministic ZIP_STORED output: 226,045 B,
SHA-256 `9b5b8ea908db7bfbac84116a7714d3f230988ae4dd00c8f91d654a537591ffe8`.

`wasi_attrs_2610_define.py` checks version and that both `attrs` and
`attr` come from the expected ZIP. The current named dependency
mount is only a candidate. The actual archived-WASI replay replaces
that one path with the predecessor's read-only project ZIP mount and
prepends its path. Both source hashes are recorded. This run did not
use the current Site, issue any production request, or establish a new
hosted library or wheel-compatibility claim.

From this directory, with an already available official source
checkout at the fixed commit and the previously archived local runner:

```sh
python3 -I -S -B build_attrs_stored.py /path/to/fixed-attrs-checkout /path/to/new.zip
node replay_attrs_archived.mjs /path/to/local/site-wasi /path/to/new.zip \
  9b5b8ea908db7bfbac84116a7714d3f230988ae4dd00c8f91d654a537591ffe8 \
  wasi_attrs_2610_define.py
python3 -B -m unittest discover -s . -p test_wasi_attrs_2610_define.py -v
```

The replay checks both archives, eight shim modules, and decompression
bounds before starting the guest. It produced 204 exact stdout bytes
(SHA-256 `42ff83c294451507f0e8803dd8918c1610fa82ee2d85fc162d81f7b3367b32e8`);
exit 0, empty stderr, 162,281,985 fuel of 350,000,000.
The host-only suite passed 4/4 with attrs 26.1.0. The separate initial
compressed-ZIP budget probe stopped at 100,000,000 fuel; it is not
the successful fixture or a production estimate.
