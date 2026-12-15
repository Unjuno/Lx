# Reconstructing the exact v56 offline pair

The inputs below were verified in memory. No WASI guest ran in this recovery and no new binary is distributed here. Use this procedure with the already retained v39 compressed baseline, v56 compressed tail, and v56 metered module. Do not substitute a similarly named artifact.

1. Verify the v39 gzip basis (16,817,348 B, SHA-256 `f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720`).
2. Use the immutable [v41 delta manifest](https://github.com/Unjuno/Lx/blob/90abaf53d262b1302d660952dddd3857bf462345/recovery/v41-delta.json) and the matching `recovery/v41-parts/` directory. Check every part's length and SHA-256 before concatenating. The assembled tar is 15,278,080 B, SHA-256 `466d43cbb833a79c4b5f6d73cd1b20cd64b03184c6b0113a56ebf9ab66a37249`. Read only the `archive-suffix.bin` member. Concatenate the manifest's decoded `header_hex`, the half-open `baseline_start:baseline_end` slice of the verified v39 gzip bytes, and that suffix. The assembled v41 gzip is 21,655,990 B, SHA-256 `e01d310d8c1e48b135a7feaa60cf26802fe5535cc9ced20af9320722cb1aac2c`.
3. Use the `python-gzip` entry in the immutable [v43 manifest](https://github.com/Unjuno/Lx/blob/90abaf53d262b1302d660952dddd3857bf462345/recovery/v43/parts.json) and matching `recovery/v43/parts/`. Check every part, then join in manifest order. The result is 20,732,508 B, SHA-256 `0894385f6d25dcac85b591c3d6724da66909d06bffb97546b45948a50a3c250e`. Apply `zstd -d -c --patch-from` using the decompressed v41 gzip as the basis. The output must be 27,972,136 B, SHA-256 `25644f83552d4f0125e00f82df282e7319a8e5bf98c41feaf53a8d316828d30a`. Take its first 16,777,216 B, SHA-256 `51a745caef1682c7ee89823011d74068f722387369170a498a6a4d29a8dad68c`.
4. Append the verified v56 gzip tail, 15,943,199 B, SHA-256 `c2acc384990c4fe46486acd2a58cbadfcf05c1c78456d851f16f287a4f8ad77e`. The combined gzip is 32,720,415 B, SHA-256 `5d1317fe77b0d899d5d9a11ac5eda8d2aee685b222fb8bce3dd458f58aceae3b`. Decode that gzip and verify the resulting ZIP before using it.

| Exact v56 pair | Bytes | SHA-256 |
| --- | ---: | --- |
| WASM | 44,926,129 | 03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652 |
| Standard library ZIP | 33,388,129 | b318959a4af86e1dff1c9575d342e1b1107d670ad8e53d0395bc27a079f4c811 |

The ZIP had 5,486 unique entries, no `_tanhsinh`, and 166,303 B of headroom under 32 MiB. The archived WASM itself exceeds the smaller current 32 MiB artifact cap: the pair's hash match is neither admission under that cap nor permission to widen it. This is only a pinned input for offline recovery and comparison.
