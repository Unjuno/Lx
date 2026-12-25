# Existing LX GPT Sites Worker runtime

This source builds portable JavaScript and static WASIp1 modules for the **existing** LX GPT Site. It does not start a Linux execution service, register a new Site, change the main repository root Worker, run any example, or configure CI. Node is only the build host. The output serves the stock L1 /mcp Worker, not a native Python HTTP path.

## Portable source and compile-only recipes

For current WASIp1 migration candidates, see the [portable recipes and local verification guide](recipes/README.md). These host-side entrypoints check pinned inputs and selected source or compile-only roles; they do not replace the existing runtime material contract below, activate the candidates, or certify an original scientific guest calculation.

## Exact scope

Repository placement: add this subtree at a reviewed `Unjuno/Lx` main base `09fb44b8013d8cf6c82deb50623f266380ea66e2`. The official source inputs come from the separately held v71 source `685e18134ccd34147fe5642e724baf42fcde4b73`; they do not pretend to be the current GitHub root Worker. `source-v71/` preserves canonical source inputs and build-order witnesses. Do not run its legacy packaging scripts as a data-acquisition substitute. The unneeded historical legacy migration source is not shipped. The provenance pin is retained, and the three safe source-only normalization seams are verified against the same canonical unstamped old entry. The new composer builds one unstamped entry directly from that source and verifies reversal to the original and the earlier exact five-profile composition. The six-profile entry is initially off, keeps old plot/default and legacy numerical routes, and has no bound Image owner verification hook.

## Inputs and build

This directory is source, not the complete saved Site payload. Obtain the complete same-Site immutable v71 baseline **only through an approved and supported mechanism** before building. The historical archive metadata alone is not an artifact. This local build path needs its real extracted tree. A provider-supported opaque copy-forward would need a separate authoritative integration; a GitHub write does not supply either.

A separately approved private input directory must contain:

- `baseline/`: all provider-relative regular files in the authoritative exact existing v71 inventory, including the old stamped `server/index.js`, default runtime, plot assets and hosting roles; no synthetic substitutions.
- `old-inventory.json`: normalized independently verified provider evidence. Its `version_number` is 71; `archive_bytes` and `archive_sha256` refer to the exact existing saved archive. `regular_files` lists all 105 rows as `{path,bytes,sha256,mode_bits}` (numeric permission bits). Pass the SHA-256 of this independently verified **exact JSON file** to the command. The program validates bytes and layout, not the authority of a self-declared manifest.
- `hosting.json`: the privately supplied existing exact source hosting configuration, not a new Site template and not part of this Git patch.
- `private-case-bindings.json`: the separately approved, exact private case manifest. Do not put it in Git. Its schema is `lx.private.gpt-sites.runtime.case-bindings/v1` and its byte-level commitment is in `material-contract.json`. It supplies the fixed Image case and shared prior NumPy mask/fixture pins and the expected private comparison renderings, not case bodies or authorization. Do not substitute public samples or make a replacement manifest. A missing or different file fails before baseline bytes are read or output is created.
- `addons/`: exactly the 17 target-relative physical server files in `material-contract.json`. The 18th addition is the Image selector, generated from the public `.mjs.in` source and the approved private case manifest. Supply the reviewed Image modules, the existing five material pins and the already validated exact WASIp1 binaries. Do not add a replacement default evaluator/assets, Node test host, or any private result/input. The six gzip objects are a separate content-addressed data band with no upload in this build.

With an independently approved exact inventory and the legitimate inputs:

```sh
node sites/l1/gpt-sites-runtime/scripts/build-existing-v71-offline.mjs \
  --verified-local-input /private/approved-lx-materials \
  --new-unstamped-output /private/fresh-build/dist \
  --verified-old-inventory-sha256 <independently-verified-exact-json-sha256>
```

Missing inputs, special mode bits, wrong format, collisions or a differing hash stop the build. It prepares one fresh directory, copies the 104 old non-entry files byte-for-byte, adds the 18 exact new server leaves, and produces one replacement `server/index.js`. It rereads only the fresh 123-file output, compares every size, SHA-256 and permission mode, and returns the complete unstamped after inventory on stdout outside the payload. Keep that receipt separately. It does not call Sites, GitHub, CI or any guest. A successful build is still unstamped; the existing exact `source-v71/scripts/stamp-runtime.mjs` is the next step, run from the parent of that fresh `dist`, only in the authorized supported package flow. The real provider must separately validate the full archive, runtime/module capacity, unchanged physical binding/ACL, retained state and rollback then cutover. This source does not bypass these steps.

## Evidence boundaries

The exact Image original case succeeded once through the real stock /mcp selection path in a private Worker-host fixture. The actual producer and independent saved-named two-read evidence are retained separately and are not part of this Git tree. The original science counts once. The later complete six-profile entry was regenerated from canonical source and parsed, **not** executed in a guest or observed on the hosted Site. An unshipped private owner fixture, Node test digest shim, local bucket and result bytes are not part of this runtime or Git patch. Existing runtime capabilities and existing saved results must not be inferred from those local proofs.
