# Reattach the recovered L1 v43 runtime on a private Site

1. Run `recovery/restore-v43.sh` with the ID of your owner-only Site and an empty output directory. All checks must pass. Use your own private `PROBE_LOG` R2 binding.
2. In the recovered directory, read `fixtures/site-wasi/runtime-archive.json`. Store the three recovered files as private objects, with write-if-absent and the specified SHA-256 supplied to the supported R2 writer. The binding paths all start with `research-runner/runtime-archive/v1/`, followed by:
   - `recovered/v43/zip-head.bin`: `python.parts[0].sha256`
   - `recovered/v43/zip-tail.bin`: `python.parts[1].sha256`
   - `recovered/v43/fonts.bin`: `fonts.compressed_sha256`
   Use each file's own expected byte length. If using a Sites staging build, follow [the owner-authorized seed pattern](../seed-reference/README.md), creating one fixed route per file and checking each write. No public bucket access or original account credentials are needed. Do not use the concatenated source ZIP as the first part.
3. Read the objects back and verify the three byte lengths and object hashes. The production loader also checks the combined gzip and inflated Python ZIP, and both forms of the font object. Deploy the rebuilt `dist/` without the staging routes. Check the expected runtime fingerprint printed by the restore script and run one representative `runner_submit_site_wasi` job using `matplotlib-canary.py`.

This recreates the code and runtime bytes. It does not restore the identity, deployment history, data, job records, or permissions of an old Site.
