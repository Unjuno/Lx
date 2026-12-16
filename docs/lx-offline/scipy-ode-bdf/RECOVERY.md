# Cold recovery of the compact SciPy ODE profile

A fresh checkout of LX contains the inputs needed to recover the exact WASM and standard-library ZIP used by both [BDF](guest-receipt.json) and [ZVODE](../scipy-zvode-adams/guest-receipt.json). No private archive, original site, credentials, package install or native build is needed. This is an offline recovery route, not a Sites deployment.

## Recover and verify

Use Python 3.12.16 with zlib 1.4 for the exact historical gzip framing and Node v24.24.0 for admission. From the checkout root:

```sh
set -eu
work=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/ode"
for profile in scipy-ode-bdf scipy-zvode-adams; do
  recipe="docs/lx-offline/$profile"
  node "$recipe/run_once.mjs" "$work/ode/ode.wasm" "$work/ode/ode.zip.gz" \
    "$recipe/fixture.py" "$recipe/oracle.py" "$work/ode/loader.mjs" \
    "$work/absent-$profile" verify
done
```

The script only writes to the new output directory. Omit the output argument for a read-only integrity check. Both admission commands should exit 0 with `"admitted":true,"instances":0`. Neither command starts a guest or creates a journal. Leave the final argument as `verify`; do not replay a started attempt with an unknown outcome. Numerical acceptance comes from the two linked historical receipts, not from this recovery.

## Exact inputs and outputs

The script checks all 50 public [v38 parts](../../../recovery/manifest.json) and the complete 35,615,669-byte compressed tar. The immutable [source parts and loader](https://github.com/Unjuno/Lx/tree/a976021f01849bf6ab1d4716285881006cf5fd83/recovery) were used for the recovery test. It reads only the WASM, stdlib, and pinned shim files from the tar: no general extraction, Site project-ID rewrite, or runtime install.

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| Complete public v38 tar.gz | 35,615,669 | `968f4739eed8cdf5f955bd2057b48458cc12772b8c7e5649afc292ee2af53719` |
| v38 stdlib gzip | 16,797,316 | `927e5b5cc75775fc55144a1fd3853744d65ab7d08a3323a06bb3bd4f843b988c` |
| Decoded v38 ZIP, 2,653 entries | 17,039,142 | `bd23e9c97d9afbffe3dfa079ce1019046f4f7a10bd95eb39df9729acdf9c8191` |
| Recovered ODE WASM | 27,543,386 | `fc6351db24627f44399f1565612c1ee4438c9241468026a4c73372dfb347a096` |
| Recovered compact ODE ZIP, 2,011 entries | 15,114,028 | `ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db` |
| Recovered historical ODE gzip | 14,928,238 | `c622ee6fe715d95c58afef1e8a7126603395396cdc53f38614c69f50a1f752d8` |
| v43 loader used by the two ODE recipes | 6,570 | `4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5` |

The original ODE archive is exactly the first 2,011 entries of the v38 ZIP. The recovery script preserves the compressed member records and the central-directory entries, writes a new end record, and checks the exact output digest and all member CRCs. The public v38 tar also contains the exact shim inventory and metadata expected by the archived v43 loader, so npm is not used. The v38 loader itself is a different file.

See [the runtime catalog](../PROFILES.md) for which fixed workflows share this core, which need additional assets, and which have run together.
