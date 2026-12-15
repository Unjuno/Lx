# Exact VTU archived runtime recovery

This recipe rebuilds the **old local CPython 3.15.2 WASI runtime** required by the [VTU read/write fixture](https://github.com/Unjuno/Lx/tree/b52837ac3af247c7bcf831ee0daf27d84870f345/sites/l1/offline-expansion/vtu). It does not restore the current Site, install packages, or access any Site account. This is not a security or production requalification of this old research runtime.

## Pin the seed inputs

| Input | SHA-256 / origin |
|---|---|
| `l1-numpy-metered.wat` (271,279,597 B) | `a5930aad502d5654ea4210411e888db6ca25aad8bf11399840e39b31bf098370`; retained archived metered WAT source. This is the **first input not supplied by a clean public GitHub checkout**. |
| `wabt-1.0.39-linux-x64.tar.gz` (4,913,212 B) | `1df1254b6639f5f1f89665907ee8cd0cd30114f40483515e583cccb86240840f`; [WABT release 1.0.39](https://github.com/WebAssembly/wabt/releases/tag/1.0.39); retained Linux x86-64 builder. |
| `python315-numpy.zip` (13,994,223 B) | `74eb0fd9770cf2dd7b3fe1504466a9507e1871a1106e32d7d3c98fbc49a2bded`; retained **pre-SVG** 1,700-member CPython/NumPy capsule. It is not the final ZIP, and obtaining this exact seed from public-only inputs is also unverified. |
| `research-integrated.zip.gz` | `f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720`; verified v39 donor; the [old v39 recipe](https://github.com/Unjuno/Lx/blob/b52837ac3af247c7bcf831ee0daf27d84870f345/recovery/restore-v39.sh) has that pin. The retained v29 gzip `36dd01c4b0343e3d84a2e6ed78dc0da252da0cbd46ec25244a4f8b3f24ca6a0a` supplies the same 33 SVG members. |
| `bjorn3-browser_wasi_shim-0.4.2.tgz` (31,373 B) | `9c0281520d0e99f027ec7c1c79b4036c0f8168ed9bf98aba19db4737a1333782`; retained npm package, metadata identifies `@bjorn3/browser_wasi_shim@0.4.2`. |
| `archived-runtime.mjs` (4,192 B) | `e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3`; exact original text source, bundled with this local recovery handoff, not compiled or changed. |

The ZIP reconstruction reserializes the 1,700 base members in existing order and 33 sorted, exact SVG donor members at zlib level 6 and DOS timestamp 2026-12-10 18:20:10. The verified host used Python 3.12.16, zlib 1.4 and Linux x86-64. Packagers with different zlib bytes must fail the pin rather than update it to declare success. The installer extracts only named safe members after verifying the archive pin. The old expected Wasm and final ZIP are **not inputs** and were used only for a separate byte-for-byte comparison.

## Recovery and preflight

~~~sh
# Absolute paths; OUT must not exist.
python3 -IB rebuild_vtu_runtime.py \
  --metered-wat "$SEED_WAT" \
  --wabt-tar "$WABT_1039_TAR" \
  --numpy-base "$PRE_SVG_NUMPY_ZIP" \
  --svg-donor "$V39_OR_V29_GZIP" \
  --shim-tar "$SHIM_042_TGZ" \
  --runner-source ./archived-runtime.mjs \
  --output "$OUT" > rebuild-evidence.json

# VTU_FIXTURES is the exact published fixture directory (or an exact copy).
# Generate the synthetic input in a writable copy, not in a clean checkout.
node "$VTU_FIXTURES/make_binary_fixtures.mjs" "$VTU_FIXTURES"
node "$VTU_FIXTURES/verify_binary_wasi.mjs" "$OUT" "$VTU_FIXTURES" --verify-only
node "$VTU_FIXTURES/verify_binary_write_wasi.mjs" "$OUT" "$VTU_FIXTURES" --verify-only
~~~

Inside the build: `wat2wasm --enable-all INPUT -o l1-numpy-metered.wasm`; `wasm-validate --enable-all l1-numpy-metered.wasm`. The two WABT binaries are separately pinned. Recovery checks the full nine-file shim inventory preimage, plus the package metadata and runner individually.

## Verified result

| Recovery output | Verified SHA-256 |
|---|---|
| `l1-numpy-metered.wasm`, 14,766,913 B | `ff58ba1edd26d03dedc25d1e80399101f31c8b8e46236cf05133c0c76c60331f` |
| `python315-l1.zip`, 14,055,590 B | `6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276` |
| `shim-candidate/runtime.mjs` | `e549fe0e91cd3d6a0d76399a5d1e77589785e29cbf5d51d6cf1a3c86daa39ef3` |
| shim `package.json` | `4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c` |
| Sorted nine-file shim inventory | `699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9` |

[Build evidence](rebuild-evidence.json) records those exact pins. Both published binary VTU preflights accepted the rebuilt directory; no extra guest started during recovery. A missing-WAT check stopped before output creation. The archived execution/readback results were verified separately on the byte-identical original runtime in the clean-checkout replay. Without the retained metered WAT and pre-SVG base capsule, a cold, public-GitHub-only rebuild remains unproven; a nearby source checkout or newer Wasm does not substitute. Nothing was uploaded or deployed.
