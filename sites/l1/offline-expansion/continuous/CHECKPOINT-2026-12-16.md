# Offline checkpoint after the cloud reconnect

Scope: isolated archived LX only; no Sites deployment or live execution.

## KMeans

- **Native capsule test passed**, and is tracked in [the capsule probe](../native-kmeans/capsule-probe/NATIVE-CAPSULE-EVIDENCE.md). It did not run an estimator.
- The historical ZIP was reconstructed from 22 verified v41 pieces, the first 14 v43 pieces, and the retained suffix/overlay. The expanded 33,388,683-byte v59 ZIP matched SHA-256 `7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3`; all 5,486 entries passed CRC. The new metered WASM paired with it was 57,189,096 bytes, SHA-256 `0dbcff23143643751e658dc87a10aa9f998667e7c7644a226de20903072a0819`. The ZIP is the historical artifact; the paired WASM is a new isolated build.
- **First paired estimator attempt: terminal failure before fit.** The actual runner receipt was independently inspected before reset; its SHA-256 was `dd060d82270a8256f4821618b43575ebbeb84136392956c455e876e24be8887f`. Exit 1, no termination trap, 542,897,162/650,000,000 fuel, zero stdout. `sklearn.cluster` eagerly imports affinity propagation, whose import of `euclidean_distances` failed because the curated `sklearn.metrics` initializer does not export it. The ZIP does contain `sklearn/metrics/pairwise.pyc`; whether it imports with the required closure was not established. This document records checked evidence; it is not the lost raw receipt.
- The expected centers `[[0,0.5],[10,10.5]]`, labels `[0,0,1,1]` and inertia `1` were independently computed, not returned by the guest.
- After reconnect, both temporary large artifacts were absent at their former locations. Reuse their exact hashes for restoration. Only launch a new qualified candidate once its provenance, input and limits are verified.

## Unresolved attempts

- A separate deferred-initialization interpolation attempt and the later cKDTree attempt lost their sessions before their terminal receipts could be retrieved. Neither is a pass nor a confirmed stop. Do not blindly replay them.
- Retained offline results include the [HiGHS solve](../native-linprog/fft-acceptance/README.md), [SciPy FFT](../native-linprog/fft-probe/fft-result.json), [HiGHS statuses](../native-linprog/status-probe/highs-status-result.json), and [confidence-interval API boundary](../bulk-intake/scipy-confidence-boundary/README.md). Earlier [interpolation evidence](../scipy-interp/README.md) distinguishes the host reference from archived failures.
- Recovery of a runnable artifact is separate from recovering the GitHub text evidence and from a successful new computation.
