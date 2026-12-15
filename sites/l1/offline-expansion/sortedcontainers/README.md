# Sorted Containers 2.4.0: offline dependency candidate

This work does not install anything, contact a Site, call Codex, fetch an
external runtime or certify package-wide compatibility. An older local
multi-library test sorted three elements; this candidate tests a separate
self-contained package and a richer, still bounded operation. It must not be
counted as a new hosted verification.

## Provenance and verification

- Cached official wheel `sortedcontainers-2.4.0-py2.py3-none-any.whl`,
  29,575 B, SHA-256
  `a163dcaede0f1c021485e957a39245190e74249897e2ae4b2aa38595db237ee0`.
  The earlier cache's own download manifest gives that exact digest. No download
  was performed in this task.
- The wheel has four Python modules, one copyright/license notice, and its
  distribution metadata. All 9 entries match RECORD and pass ZIP CRC. Each
  module and the notice matches its Git blob in the original
  [Sorted Containers v2.4.0 commit](https://github.com/grantjenks/python-sortedcontainers/tree/a1f52d6713dd2c2713a881d4f4d86ed68ff71cab).
  Py2/Py3 `none-any`, pure package, zero `Requires-Dist` or
  `Requires-Python` declarations. This is not a guarantee of arbitrary
  Python versions.
- The author notice is preserved byte for byte. The dependency ZIP includes
  the full Apache-2.0 text from the [ASF Git blob](https://api.github.com/repos/apache/www-site/git/blobs/d645695673349e3947e8e5ae42332d0ac3164cd7),
  SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`.
- Use the existing LX pure-wheel selector at
  `ef673b7a5298699e452f434823231b21d6b450c5`; do not run upstream setup.
  The candidate uses ordered, normalized ZIP_STORED entries (no deflate version
  dependency), 6 entries, 133,844 B, SHA-256
  `1cc38ec21dd68f923aa7c519a42abf80c8ceb7bd4f2c372bb416a173d1a2bf60`.
  Every byte is read back, and two separate generations agreed exactly.
  The archive is an **LX dependency candidate**, not another upstream wheel.

## Reproduce locally, no network

```sh
python3 -B prepare_candidate.py --repo "$PINNED_LX_REPO" --wheel "$PINNED_WHEEL" \
  --apache-license Apache-2.0.txt --output bundle-a.zip > proof-a.json
python3 -B test_candidate.py "$PINNED_LX_REPO" "$PINNED_WHEEL"
node verify_prior_wasi.mjs . "$PINNED_PRIOR_WASI_ASSETS"
```

The destination archive must not exist. Produce a second archive with a
different path and compare its entire bytes or SHA-256. The four host tests
check corruption of the wheel/payload/RECORD, upstream/notice identity, the
full license, and reproducible output. The WASI check executes the precise
bounded `canary.py` against this ZIP using a pinned old CPython 3.15.2
reactor and a local read-only mount adapter; no live Site is exercised.
Independent standard-library ordering and rank checks cover a duplicate
insertion/removal, range [4,4,6,7,9], median 6, right rank of 4 = 5, and
ordered dictionary/set behavior. Observed stdout 119 B, SHA-256
`16c87343ea91828ad52d7cd864903cc82c6e80040263e8c15707bf3e2b151cdc`;
64,122,430 fuel and exit 0 with empty stderr on the sampled old local runtime.

If landing this as a repository candidate, copy only the scripts, this
documentation and upstream license text. Do not add the cached wheel, local
runtime artifacts, generated ZIPs, JSON logs, or private paths to Git.
