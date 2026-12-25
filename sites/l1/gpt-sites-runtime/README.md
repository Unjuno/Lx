# Existing LX GPT Sites Worker runtime

This source builds portable JavaScript and static WASIp1 modules for the **existing** LX GPT Site. It does not start a Linux execution service, register a new Site, change the main repository root Worker, run any example, or configure CI. Node is only the build host. The output serves the stock L1 /mcp Worker, not a native Python HTTP path.

## Portable source and compile-only recipes

For current WASIp1 migration candidates, see the [portable recipes and local verification guide](recipes/README.md). These host-side entrypoints check pinned inputs and selected source or compile-only roles; they do not replace the existing runtime material contract below, activate the candidates, or certify an original scientific guest calculation.

## Fixed-profile source-only components

The `server-addons/server/wasi/fixed-profile/` directory provides three independently authored portable ESM components for fixed-profile host callers. These are reviewed source dependencies, not a new registered Site, a new visitor API, or a substitute for the exact private runtime material below.

- `rights-grant.mjs`: validates bounded unsigned 64-bit requested, parent and permitted masks. Strict mode is the default; an explicit attenuation mode preserves an already-audited caller's intersection-only behavior. It grants no path, descriptor, or network rights by itself. Separate private L15 and L211 host source derivatives use this helper at their existing permission calculation call sites and have generated policy/parity evidence; no original guest was executed by those derivatives. Package-relative private source layouts resolve all 11 fixed direct worker import targets (five L15, six L211) in an independent unlinked static-parser observation; author and independent current generated profile tests passed with read permission limited to the fresh source layout (16 L15, 25 L211 each). This does not establish full transitive runtime closure, build readiness or deployment.
- `retained-receipt.mjs`: validates the bounded successful raw result response, decoded duplicate keys, exact expected request/context when supplied, profile-provided terminal/metric/outcome policy, receipt and payload digests, and artifact bounds/bytes/digests. The retained receipt digest is the existing JavaScript parsed-value serialization in insertion order, not a hash of arbitrary raw HTTP bytes or exact decimal lexical representation. A self-hash-only initial lookup and an already-parsed compatibility object are not evidence of a trusted same expected receipt. Immediate post-finish verification is not an independently authenticated subsequent session. Actual private L70/L77 client/page source derivatives invoke this helper on the raw GET result path; the prior fixed begin/finish routes are unchanged. Mocked route/client tests are not a live result, visitor identity proof, or scientific acceptance.

- `virtual-console-filestat64.mjs`: a pure WASIp1 virtual character-device metadata encoder. A valid successful provider result produces a fresh zero-initialized 64-byte little-endian filestat record, with the file type at byte 16, 64-bit size fixed to zero, and separate timestamp offsets 40, 48 and 56. A supported nonzero errno is forwarded without a record; malformed input returns invalid-argument errno without partial bytes. It grants no rights and performs no host descriptor, guest-memory, filesystem or network operation. Existing caller-side protected descriptor identity, destination bounds and post-call memory/object checks remain mandatory. The independently authored helper is used unchanged at the protected-console metadata call sites in separately held L211 and L63 fixed-profile host source derivatives, with generated independent host-policy verification. This public source addition does not include or activate those private callers or establish a new Site/guest result.

From the repository root, run these source-only local tests:

```sh
node --test --test-isolation=none sites/l1/gpt-sites-runtime/tests/fixed-profile-rights-grant.test.mjs
node --test --test-isolation=none sites/l1/gpt-sites-runtime/tests/fixed-profile-retained-receipt.test.mjs
node --test --test-isolation=none sites/l1/gpt-sites-runtime/tests/fixed-profile-virtual-console-filestat64.test.mjs
python3 -I -B sites/l1/gpt-sites-runtime/tests/test_source_overlay.py
python3 -I -B docs/lx-offline/legacy-operation-ledger/validate_stage_checklist.py
python3 -I -B docs/lx-offline/legacy-operation-ledger/test_stage_checklist_v4.py
```

The source overlay verifier accepts a separately supplied exact source-role manifest and its independently verified SHA-256:

```sh
python3 -I -B sites/l1/gpt-sites-runtime/scripts/verify_source_overlay.py \
  --base <approved-absolute-source-directory> \
  --manifest <private-source-overlay-manifest> \
  --manifest-sha256 <independently-verified-manifest-sha256>
```

Do not put a private manifest, owner/source/archive identifiers, private inputs/results, a vendor shim or raw runtime assets into the Git patch. The overlay verifier checks bounded source identity and direct import edges using an intentionally limited import-line grammar; metadata-only support roles do not establish byte verification or transitive dependency closure. A physical-only import is a relocation HOLD, not deployment readiness. The manifest must remain inactive and omit final pack/result IDs. Source-only overlay verification is separate from the existing full authoritative v71 build, the current owner runtime release, and any future supported provider save/deploy.

The existing [bounded WASIp1 clock poll helper](../../../docs/lx-offline/legacy-netcdf-grid-recovery/clock-poll/README.md) remains the canonical already-published source for that narrow operation; do not duplicate it. These source-only tests never issue a guest or provider request. The version-aware original 38-case checklist and its pinned historical snapshot distinguish native release, actual original science, and independent same-ID read. Existing mandatory archive-readback CI should be reported at its actual tested scope; passing the legacy ledger check alone does not prove these new source tests or a hosted calculation.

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
