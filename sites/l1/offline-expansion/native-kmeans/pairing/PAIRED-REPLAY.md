# Reproduce the pinned offline LX KMeans pairing

**Artifact identity passed before the cloud reset. Estimator fit did not pass.** The original exact-pair run exited 1 before fitting: `sklearn.cluster` eagerly imported affinity propagation, which required `sklearn.metrics.euclidean_distances`; the curated metrics initializer did not export it. No trap or stdout; 542,897,162/650,000,000 fuel. The independent [post-reconnect checkpoint](https://github.com/Unjuno/Lx/blob/b8f12c921bcc124345028dc42e10f717c4bc82d9/sites/l1/offline-expansion/continuous/CHECKPOINT-2026-12-16.md#kmeans) records the observation and the separately passing real native BLAS/registry diagnostic. Neither is a hosted result. The two large local artifacts were lost in the reset; no new full fit or large rebuild is implied by this guide.

## Immutable artifact pair

| Local input | Bytes | SHA-256 |
|---|---:|---|
| Raw v59 Python ZIP, `python-stdlib-v59.zip` | 33,388,683 | `7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3` |
| Metered candidate, `kmeans-candidate-metered.wasm` | 57,189,096 | `0dbcff23143643751e658dc87a10aa9f998667e7c7644a226de20903072a0819` |

Do not substitute the v59 transport gzip (32,720,865 B, SHA `4b752497c8f6c7a2cb74791a9907d722a6f1a3c9cb6f38c996893653cd04405e`), the v39 boot-only ZIP, the entire upstream wasi-python ZIP, the pre-meter assembly or a similarly named native build. The exact v59 ZIP had 5,486 CRC-verified members; its sklearn KMeans Python bytecode SHA was `4eac941f6aee8df980f3cc9ed4a24d70a32da06d5be854383feaa06387e16cdb`. The Wasm has a 96 MiB memory ceiling and the regular L1 runner's 650M metered limit. The native-link recipe retains 133 earlier registrations and adds four KMeans kernels plus the BLAS capsule bridge.

## Work from a clean code checkout

The code-only build chain is published at [LX commit c6d51e9f04dfc941bccdabcb1bf5cd4424285cc5](https://github.com/Unjuno/Lx/tree/c6d51e9f04dfc941bccdabcb1bf5cd4424285cc5/sites/l1/offline-expansion/native-kmeans). Keep artifact inputs and outputs outside the checkout. `PAIR_TOOLS` is this small handoff directory containing the verifier/tests and recovery helpers; nothing below requires putting a large Wasm/ZIP in Git.

~~~sh
repo="$WORK/Lx"
code=c6d51e9f04dfc941bccdabcb1bf5cd4424285cc5
git clone --filter=blob:none --no-checkout --depth 1 --single-branch \
  --branch lx-wasi-library-expansion-offline https://github.com/Unjuno/Lx.git "$repo"
git -C "$repo" fetch --depth=1 --filter=blob:none origin "$code"
git -C "$repo" sparse-checkout init --no-cone
git -C "$repo" sparse-checkout set --no-cone '/sites/l1/offline-expansion/native-kmeans/'
git -C "$repo" checkout --detach "$code"
test "$(git -C "$repo" rev-parse HEAD)" = "$code"
test -z "$(git -C "$repo" status --porcelain=v1)"
stage="$repo/sites/l1/offline-expansion/native-kmeans"
~~~

### Restore the Python ZIP only if it is absent

Use `recover_kmeans_prefix.py` and [the archive recovery guide](ARCHIVE-RECOVERY.md). It needs an exact recovery source checkout at `b52837ac3af247c7bcf831ee0daf27d84870f345`, published metadata and part blobs, zstandard 0.25.0, the verified v39 gzip, and the verified v56 tail. The actual successful recovery needed 22 v41 and **14 contiguous v43** parts (`part-000` through `part-013`). After checking the complete 16 MiB shared head and both complete v56 hashes, it applies the immutable v59 suffix and checks both complete v59 hashes. Git access is only for obtaining the official parts; the recovery script never downloads them implicitly. Neither seed can be replaced by a nearby version.

### Restore the metered Wasm only if it is absent

Follow the published [Git kernel compile](https://github.com/Unjuno/Lx/tree/c6d51e9f04dfc941bccdabcb1bf5cd4424285cc5/sites/l1/offline-expansion/native-kmeans/git-kernels) and [raw relink](https://github.com/Unjuno/Lx/tree/c6d51e9f04dfc941bccdabcb1bf5cd4424285cc5/sites/l1/offline-expansion/native-kmeans/relink) stages with the retained archived static toolchain and baselines. They pin scikit-learn 1.9.1 Git commit `866c0f51e7560ef0303cbcc5f159df5382ea9e3f`, Python 3.15.2, NumPy 2.5.4 headers, Cython 3.3.0, the pinned SciPy LP64 declaration, and WASI SDK 34. There is no cold Git-only availability guarantee for the archived baseline link objects/inittab, retained seed files or runner. The raw relink is not an admitted execution target.

From the exact **stripped** relink (56,589,637 B, SHA `94e4bf9a0bee61247223f275fe922e82684960e23cf5f82fe4b829cf6ed059f6`), use the published [binary meter stage](https://github.com/Unjuno/Lx/tree/c6d51e9f04dfc941bccdabcb1bf5cd4424285cc5/sites/l1/offline-expansion/native-kmeans/metered-candidate). Require the input digest before writing a new output name:

~~~sh
printf '%s  %s\n' 94e4bf9a0bee61247223f275fe922e82684960e23cf5f82fe4b829cf6ed059f6 "$STRIPPED_KMEANS_WASM" | sha256sum -c -
python3 -IB "$stage/metered-candidate/meter-l1-wasm-binary.py" \
  "$WABT/wasm-objdump" "$STRIPPED_KMEANS_WASM" "$CANDIDATE_WASM"
python3 -IB "$stage/metered-candidate/verify-metered-kmeans-layout.py" \
  "$stage/metered-candidate/meter-l1-wasm-binary.py" "$STRIPPED_KMEANS_WASM" "$CANDIDATE_WASM"
~~~

These are known source recipes, not a claim that a fresh native rebuild ran after reset.

## Verify the pair without compiling, running or contacting Sites

`ARCHIVED_RUNNER` must be the retained archived runner directory with `site-wasi-runtime.mjs` (SHA `a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83`), `shim/package.json` and the eight pinned JS shim modules. The current code checkout's top-level runner file is not that archived byte sequence. The verifier checks the runner source and dependencies itself; it never calls Node/Wasm or downloads anything.

~~~sh
python3 -IB "$PAIR_TOOLS/verify-kmeans-pair.py" \
  --wasm "$CANDIDATE_WASM" --python-zip "$V59_PYTHON_ZIP" \
  --runner-dir "$ARCHIVED_RUNNER"

# Negative controls also run without either runtime binary:
python3 -IB "$PAIR_TOOLS/test-pair-preflight.py"

# Expanded controls with both exact local inputs retained:
python3 -IB "$PAIR_TOOLS/test_pairing.py" "$CANDIDATE_WASM" \
  "$V59_PYTHON_ZIP" "$ARCHIVED_RUNNER"
test -z "$(git -C "$repo" status --porcelain=v1)"
~~~

A successful identity preflight reports the exact artifact digests, 10 runner files, `wasm_compiled=false` and `guest_starts=0`. Missing/changed bytes exit 2 and produce no success JSON. Fresh post-reset [five control checks](preflight-control-evidence.json) passed, including the two same-length wrong SHA cases; positive control was synthetic, not a claim the lost pair is installed. Independently, the [published c6d51 fit wrapper](https://github.com/Unjuno/Lx/blob/c6d51e9f04dfc941bccdabcb1bf5cd4424285cc5/sites/l1/offline-expansion/native-kmeans/capsule-probe/replay-kmeans-exact-paired-fit.mjs) rejected a 33,388,683-byte wrong ZIP on SHA before Wasm compilation or instantiation ([control](published-control/negative-evidence.json)). Do not run the obsolete fit wrapper as a release-success gate: fix the scoped import closure separately, keep the original terminal failure explicit, and pin the reviewed fixture/overlay before any new fit.
