# Recover the exact KMeans-associated LX Python archive

Target is the **historical LX v59 integrated** ZIP, not the separate official full wasi-python wheel's ZIP and not the boot-only archive used for prior registration tests. Paired KMeans candidate still requires its separate native linker/kernel and fit checks. No fit or guest start in this recovery.

## Recorded exact recovery before reset

The original isolated run verified 22 v41 blobs and 14 contiguous v43 blobs. The initial failure at part-005 and later timeout at part-008 were cleared by ordinary Git paths. The result matched the complete 16 MiB head, v56 compressed/expanded archives, and v59 compressed/expanded archives. The v59 raw ZIP was 33,388,683 bytes, 5,486 members, and SHA-256 7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3. A separate post-write full SHA and CRC run also passed. This is a recorded successful recovery, not a copy of the prior raw receipt or a claim the large output survived the 15:31 UTC cloud reset. No new large restore was run after that reset.

## Reproduce

From an isolated checkout at `b52837ac3af247c7bcf831ee0daf27d84870f345`, make the following tracked inputs available by normal sparse checkout: `recovery/v41-delta.json`, `recovery/v41-parts/`, `recovery/v43/parts.json`, `recovery/v43/parts/python-gzip.part-*` and `recovery/{v43,v56,v59}/source/fixtures/site-wasi/runtime-archive.json`. The helper also accepts any read-only Git object cache for the exact tracked blob IDs and rejects every mismatching checksum. It sets `GIT_NO_LAZY_FETCH=1` so reconstruction does not silently access the network.

Use the separately retained/pinned v39 gzip and v56 tail as explicit inputs. The public [v39 recipe](https://github.com/Unjuno/Lx/blob/b52837ac3af247c7bcf831ee0daf27d84870f345/recovery/restore-v39.sh) and [v56 tail restoration delta](https://github.com/Unjuno/Lx/blob/b52837ac3af247c7bcf831ee0daf27d84870f345/recovery/v56/restore-delta.py) document their historical origins; the current verification used the retained bytes, not a Site or a new full reconstruction of those older assets.

~~~sh
# ARCHIVE_MANIFESTS defaults conceptually to CHECKOUT/recovery:
# this explicit parameter also accepts an exact staged manifest directory.
# OUT must not exist. zstandard was 0.25.0 in the verification environment.
python3 -IB recover_kmeans_prefix.py \
  --checkout "$CHECKOUT" --archive-manifests "$ARCHIVE_MANIFESTS" \
  --git-object-cache "$VERIFIED_LOCAL_GIT_CACHE" \
  --v39-gzip "$V39_GZIP" --v56-tail "$V56_TAIL" --out "$OUT"
sha256sum "$OUT/python-stdlib-v59.zip" "$OUT/python-stdlib-v59.zip.gz"
~~~

The helper rebuilds v41, validates and streams only enough sequential v43 dictionary-zstd parts to reach the exact first 16 MiB of the v43 gzip, appends the independently pinned v56 tail, then applies the strict v59 suffix overlay. Verifying the head SHA plus the complete gzip and ZIP SHA is mandatory; prefix equality alone is not acceptance. The separate `recover_kmeans_archive.py` verifier requires all 29 v43 parts and additionally checks the complete v43 archive before the same final verification.

## Provenance and acceptance pins

| Object | SHA-256 |
|---|---|
| Retained v39 gzip, 16,817,348 bytes | `f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720` |
| Reconstructed v41 gzip | `e01d310d8c1e48b135a7feaa60cf26802fe5535cc9ced20af9320722cb1aac2c` |
| Reconstructed v41 dictionary ZIP | `2af060854f3ec0207c5ce3ec14aa0a0015851f69425859d0882c194dbb72eb41` |
| Shared v43/v56/v59 16 MiB head, required | `51a745caef1682c7ee89823011d74068f722387369170a498a6a4d29a8dad68c` |
| Retained v56 tail, 15,943,199 bytes | `c2acc384990c4fe46486acd2a58cbadfcf05c1c78456d851f16f287a4f8ad77e` |
| Expected v56 gzip and ZIP | `5d1317fe77b0d899d5d9a11ac5eda8d2aee685b222fb8bce3dd458f58aceae3b` / `b318959a4af86e1dff1c9575d342e1b1107d670ad8e53d0395bc27a079f4c811` |
| Expected v59 gzip 32,720,865 bytes and ZIP 33,388,683 bytes | `4b752497c8f6c7a2cb74791a9907d722a6f1a3c9cb6f38c996893653cd04405e` / `7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3` |

Separate upstream full-wheel provenance, not a substitute: local `wasi-python 0.1.7` wheel SHA `56422778418171b1020d01e822ecba2393e9fcab704e90ecf6ae098469aa74fe` contains `wasi_python/artifacts/python-stdlib.zip` (78,559,022 bytes, `fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4`) and `sklearn/cluster/_kmeans.pyc` (`71c80877dcead403e2eed4dbd925553723b96cf6ccd26f84a18bbb660d5e3d12`). Those bytes independently match the upstream reference fixture pins, but do not prove estimator execution or the exact L1 pairing.
