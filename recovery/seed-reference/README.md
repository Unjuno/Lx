# Provision the exact runtime archive on a restored private Site

The archive reconstructed by `recovery/restore-v41.sh` is **deployment data**, not a user dataset. It must be written in a private R2 bucket bound to the restored Site as `PROBE_LOG`. Hosting on a public Worker or relaxing the private access policy is unsupported.

1. Verify the target is owned by you and only you can access it. Set up normal Sites service authorization for that Site or use its signed-in owner interface. Do not use the old site's credentials.
2. In a temporary owner-only staging build, use `createFixedArchiveSeed` from `seed-handler.mjs` behind the hosting auth gate, with an additional random, expiring owner nonce (compare only its digest), the exact destination origin and path, and Cloudflare's native `FixedLengthStream`. Set `expected.bytes` and `expected.sha256` from `fixtures/site-wasi/runtime-archive.json`. Send the reconstructed `recovered/l1-runtime-v41.zip.gz` exactly once as the PUT body, with content type `application/octet-stream`. The server uses a conditional write; do not replace an existing object. This staging operation needs no code execution or access to previous job data.
3. Read the resulting object back with `loadPinnedRuntimeZIP` using the same spec, verifying both hashes and sizes before switching to the production build. If the object is wrong, missing or inaccessible, stop. Do not point the job runtime at any alternate version.
4. Publish the clean rebuilt `dist/` on that same private Site with the same R2 binding, **without** the temporary staging endpoint. Confirm one small C CSV/groupby MCP job and the runtime fingerprint. Existing jobs and datasets require their own backups.

The restore smoke script exercises a fresh empty store fixture and then the exact archive. It does not claim to have created a second hosted Site or migrated old data.
