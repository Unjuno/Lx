# Stock WASI shim restoration: v76 measured evidence

## Scope and concrete defect

The existing Site WASI runtime resolves `./shim/dist/index.js` relative to `site-wasi-runtime.mjs`. In the v75 generated artifact and its official local package, that static target and the eight runtime JavaScript files of `@bjorn3/browser_wasi_shim@0.4.2` were absent. The pinned published package identifies the same entry point and six required bindings. The failure was observed before a normal Python result. This establishes a concrete packaging defect, consistent with the measured generic call error, not the unique cause of every historical failure.

The source repair restored only the eight original stock JavaScript paths already covered by the preserved package metadata and both upstream license notices. A bare `dist/` ignore rule also matched the vendored directory; the repaired commit explicitly held exactly the eight additions. Independent comparison verified all eight Git blob IDs from the official distribution, the clean committed tree, and the unchanged other source entries. No replacement implementation or package install was used. The separately measured ESM link-only proof resolved all 14 stock relative requests and all six imported bindings without evaluation or starting a Wasm guest.

## Official build, archive and live acceptance

- The ordinary official local package was independently checked without extraction: 119 archive entries, 63,689,057 regular file bytes, 18,358,402 compressed bytes. The stock runtime files were included.
- The existing owner-only Site was updated to v76 through its ordinary deployment route. A separate live owner/runtime gate matched the intended runtime and all other measured capability fields; the guest memory limit remained 96 MiB and the 2 MiB segmented transfer limit remained intact.
- This is local official-package content evidence plus live owner/runtime/capability evidence. Exact byte identity of provider-stored raw archives was **not** established. No new Site or broadened public access is claimed.

## Prior-data regression after the update

Independent old-result checks preserved a previously successful base result with its original runtime, and preserved a previously failed Control result without adding a new result or retroactively rewriting its failure context. One previous Optuna transfer range of 65,536 bytes was independently read back byte-exact. This is a measured range regression, not a claim to have reread that entire transfer.

## Genuine scientific measurements

Each new calculation below used its existing original scientific source and inputs in the corrected owner environment. The independent checker read the same retained result, matched its receipt, identity, execution manifest, runtime and standard streams, and applied a numerical oracle. Exit code 0 and no stderr were observed in all four.

| Case | Measured result | Runtime and scope |
| --- | --- | --- |
| Base NumPy/SciPy/Pandas | Linear solve [2.000000000000001, 2.9999999999999996]; groupby a=3, b=4; active assertions; 181-byte stdout identical to the previous successful case | Python 3.15.2; NumPy 2.5.4, SciPy 1.18.1, Pandas 3.1.0; current compatibility regression, no new historical case increment |
| Control 0.10.2 original step | 101 finite time/response pairs; maximum time error 8.881784197001252e-16; maximum response error 3.3306690738754696e-16 by both direct exponential and expm1 oracles; final response 0.9932620530009145; exact original assertions passed; stdout 3,013 B | Python 3.15.2; NumPy 2.5.4, SciPy 1.18.1; original two restored input ZIPs, same retained result independently checked; one newly verified original case |
| Optuna 4.3.0 original GridSampler, seed 4 | Four COMPLETE trials in order x = 0, 1, 3, 2 with objective losses 4, 1, 1, 0; exact best x=2 and value 0; independently verified against objective and historical order; stdout 267 B | Python 3.15.2; exact restored directory and two ZIPs; scoped original GridSampler case, not RDB or full package coverage; one newly verified original case |
| Dask 2025.5.1 original array sum | int64: 100,000 records, 13 partitions of length 8,192 (last 1,696), exact arithmetic-series sum 4,999,950,000; independent N(N-1)/2 oracle; stdout 161 B | Python 3.15.2; NumPy 2.5.4; exact restored directory and two ZIPs, synchronous scheduler only (not distributed or broad package coverage); one newly verified original case |

These are actual owner-Site runs and independent retained-result verification, not local synthetic tests, a library-import count, a new general package-coverage claim, or proof of cold archival retrieval by itself. The historical 38-case migration tally at this checkpoint is 9/38 (base revalidation adds zero; Control, Optuna and Dask add one each). No change to other cases is inferred here.

## Reproduction and continuing gate

Use the separate stock-shim verifier and test recipe on a clean checkout before an ordinary build. The source fixture and generated output must both retain the pinned eleven-file runtime subset; archive content and live owner acceptance remain separate gates. The standalone verifier/test recipe was separately measured in an exact preserved local mirror (Node 24.24.0, exit code 0, TAP 5/5, no stderr): one positive authentic stock/link-only check, three in-memory negative controls (missing required index, one changed byte, and an extra member), and their parent test. The missing-index test did not remove a real source file. Earlier CLI discovery and inherited input-type failures were retained; the corrected explicit-file route passed without changing the mirror. No stock evaluation or Wasm guest occurred. This was local verification, not a new clean GitHub checkout or a measured CI result. Existing CI behavior is unchanged by this grouped proposal. Only actual original-case computation with independent saved-result reading can increment the formal tally.
