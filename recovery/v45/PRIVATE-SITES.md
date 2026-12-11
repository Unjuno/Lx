# Reattach the v45 legacy Python assets

Restore via `bash recovery/restore-v45.sh YOUR_PRIVATE_SITE_PROJECT_ID NEW_EMPTY_DIRECTORY`.
Keep the same three v43 runtime objects in the owner-only `PROBE_LOG` binding,
as explained in [v43 recovery](../v43/PRIVATE-SITES.md). Also write the following
two exact files from `recovered/v45/` as **private** R2 objects under
`research-runner/legacy-archive/v1/` followed by their SHA-256. Use exact
size, expected SHA, write-if-absent, and owner-auth staging if applicable.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `cpython-stdlib.bin` | 2,545,550 | `2bd3394a145bfbbe5bbc9d9d6ab9136abbb986c6fef6c142b3a2962227aa5c28` |
| `numpy-wheel.bin` | 2,960,568 | `a292c1f5d7d8a2208cd5e94fc467604c131cabcd2fc14fed6eefde121e7fabdf` |

The executable Wasm modules remain in the deployment as static imports.
Do not make the storage public. After checking both files, replace any staging
worker with recovered `dist/`, and run one tiny legacy MCP job and one WASI
smoke. This procedure restores only code/runtime packages, not old job history.
