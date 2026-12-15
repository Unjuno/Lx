# Genuine KMeans Python metrics closure (source-only after reconnect)

The preceding exact original-v59 attempt is reproduced byte-for-byte in
`verified-v59-original-fit-terminal.json` (SHA-256
`dd060d82270a8256f4821618b43575ebbeb84136392956c455e876e24be8887f`).
Its guest exited 1, no trap, no stdout, at 542,897,162 / 650,000,000 fuel.
No fit ran: the broad original `sklearn.cluster` initializer imports
affinity propagation, which requests `sklearn.metrics.euclidean_distances`,
not an export of the scoped v59 metrics initializer. The already-passed
native registry/GEMM check is a separate result.

## Exact candidate source change

1. Retain the 26 direct cluster public names but import their genuine
   original modules on demand. Importing KMeans no longer first imports
   unrelated affinity propagation.
2. Keep the three v59 classification exports, lazily, and expose the genuine
   Euclidean distance function. No classified operation is removed.
3. Expose the six exact source definitions needed by upstream Euclidean
   distances, with their real sklearn/NumPy/SciPy imports. The source-only
   proof compares all six full function ASTs against official
   [scikit-learn 1.9.1 Git source](https://github.com/scikit-learn/scikit-learn/blob/866c0f51e7560ef0303cbcc5f159df5382ea9e3f/sklearn/metrics/pairwise.py),
   including decorators, and computes their dependency closure. Preserve
   the full original pairwise bytecode as a lazy fallback for other
   exports. A simple call-site-only import patch was rejected because
   two unrelated decorators evaluate `ArgKmin.valid_metrics()` when the
   full module is imported.
4. The native Wasm and genuine original `sklearn/cluster/_kmeans.pyc`
   are not edited. The package uses no mathematical substitute or stub.
   The candidate builder will require Git source identities and exact
   paired bytecode source hashes, keep the exact baseline members, verify
   every untouched payload and offset, and enforce the existing 32 MiB
   archive cap.

The source-only verification passed. The Cloud reset removed both the
known native candidate and paired v59 ZIP. No Python overlay ZIP was
built or guest run on this reconnected environment. To build the overlay
after the exact archive is restored:

```sh
python3.15 -I -B build-v59-kmeans-python-closure.py \
  "$EXACT_PAIRED_V59_ZIP" v59-kmeans-genuine-metrics-candidate.zip
```

Use CPython 3.15.2. Before the next actual fit, also verify the previously
validated metered Wasm SHA-256
`0dbcff23143643751e658dc87a10aa9f998667e7c7644a226de20903072a0819`
and explicitly pin the new overlay ZIP digest. The 96 MiB / 650M L1
limits and original four-point estimator fixture do not change.

## Independent review and compatibility limits

The KMeans module uses the public and private Euclidean functions from `sklearn.metrics.pairwise`; the scoped closure preserves those genuine pinned implementations and leaves the archived estimator bytes unchanged. The presence of lazy names in an initializer is not a runtime-compatibility claim. In particular, `AffinityPropagation` additionally imports the top-level `pairwise_distances_argmin`, which this candidate does not expose. Retaining original pairwise bytecode as a fallback also does not demonstrate that all of its optional native dependencies are available. Import timing and module identity may differ. Neither the scoped import nor the real estimator fit has passed on a rebuilt candidate yet.
