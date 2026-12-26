# Segmented transfer 2 MiB source overlay

This reproducible source-only overlay keeps the historical `source-v71` snapshot unchanged. It verifies the exact two source files from that snapshot, changes only the segmented transfer maximum (1 MiB to 2 MiB), its tool description, and its matching diagnostic declaration, then verifies the exact new SHA-256 values. The 64 KiB chunk size, raw/indexed transfer behavior, immutable finish, owner authorization, recovery logic, and other source bytes remain unchanged.

From the repository root:

```sh
node docs/lx-offline/site-runtime-provenance/segmented-transfer-v2-overlay.mjs verify "$PWD/sites/l1/gpt-sites-runtime/source-v71"
node --test docs/lx-offline/site-runtime-provenance/segmented-transfer-v2-overlay.test.mjs
```

To prepare a **fresh**, canonical owner-local output directory **outside** the historical source tree containing only the two amended source files:

```sh
node docs/lx-offline/site-runtime-provenance/segmented-transfer-v2-overlay.mjs emit "$PWD/sites/l1/gpt-sites-runtime/source-v71" /absolute/fresh-output
```

The emit operation checks each new file by same-file-descriptor SHA-256 readback and refuses a changed named file or output root. The script does not alter the historical source, deploy a Site, start a guest, obtain credentials, or certify a scientific case. Existing owner-only Site build, archive validation, publish, live capability, and same-ID result checks are separate. Client tool schema refresh must use the official connected-plugin workflow; a server capability alone does not prove that refreshed tool calls can be made.

