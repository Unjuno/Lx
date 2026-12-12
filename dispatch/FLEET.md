# Lx: private Sites worker fleet
For a fresh, owner-only replica, start with the [canonical L1 v68 restoration guide](../recovery/replica/README.md). Keep native MCP authenticated and compare the restored runtime build with the reference before routing jobs. A source restore does not copy buckets, private uploads, credentials, or job state. Do not publish the runner to the workspace or the public.
 
For the optional **legacy** native Sites service route (not an exact v68 replica), apply `recovery/fleet/insert-owner-jobs.py` to both restored `worker.mjs` and `dist/server/index.js`. Run `node scripts/stamp-runtime.mjs` and `node scripts/validate-artifact.mjs`; keep the resulting build hash. The patch changes the runtime build: do not use it for an exact canonical replica. Publish via Sites, leaving MCP authenticated with its separate OAuth flow. This route is appropriate only for a verified owner-only Site; **do not use it in a public or shared Site**. Before enabling routing, check the owner-only policy and verify unauthenticated requests are rejected, an authorized request returns the expected build, and a short NumPy job succeeds. Only the five explicit bounded runner operations are accepted by the owner service path.
 
## Dispatch
- Use a private registry JSON object with entries `"L4": {"url":"https://l4.YOUR-VERIFIED-HOST.chatgpt.site/api/lx/jobs/v1","build":"..." }` for each **verified** service route. An existing MCP-only Site may instead use its exact authenticated `/mcp` endpoint. Use the build SHA observed on that Site, not its display name.
- For each entry use the matching authorized, short-lived token in its local environment variable (e.g., `LX_TOKEN_L4`). A service token goes only to its exact owner Site route using the Sites header; an MCP OAuth token goes only to its exact MCP endpoint in the Authorization header. The client never follows redirects. Do not store tokens in registries, source, or the SQLite ledger.
- Example with a private JSON batch: `python dispatch/fleet.py --db private.sqlite enqueue batch.json`; `python dispatch/fleet.py --db private.sqlite run --sites private-sites.json --concurrency 2`; check with `python dispatch/fleet.py --db private.sqlite status`.
- Same job ID plus changed payload is rejected. Before network submission SQLite pins the worker, exact origin, build, code hash and request ID. Ambiguous sends are resolved only by consulting a receipt on that same worker. Receipt missing, changed endpoint, expired results and mismatches never cause rerouting or automatic resubmission. Explicit busy retries remain on the same Site. Persist final output and digest before the slot can accept another job. The authenticated origin, not a legacy site label in the payload, is the routing identity.
- This release admits inline Python with advertised base packages and optionally registered dependency ZIPs (see below). Site-local dataset IDs and dependency ZIP provisioning are separate; replicas share neither their buckets nor request ledgers. Sites account limits are shared; independent endpoints do not establish independent physical cores or linear throughput.

## 完全なテキスト出力を必須にする
JSONや次ジョブへの受け渡しなど、stdout / stderr の欠落を許容しないジョブでは、`fleet.py` のジョブ定義に `"require_complete_text": true` を指定します。選択しないジョブの扱いは従来どおりです。この設定はクライアント側の判定であり、実行サーバーへは送信しません。

終了コードが0でも、切り詰めフラグやバイト数が欠落・不一致なら、台帳は `failed` / `incomplete_text_output` を記録します。元の実行結果・終了状態・ダイジェストは保存し、自動再実行や実行先変更は行いません。L1 v68の[UTF-8境界での計測](../recovery/performance/l1-v68-utf8-output-boundary-20261212.json)を参照してください。

## Preflight a queued batch

After enqueueing and before running, use `python dispatch/fleet.py --db private.sqlite plan --sites private-sites.json`. This opens the ledger read-only and calls runner capabilities without submitting jobs. It gives a per-job, per-Site reason, such as an incompatible build, missing credentials or dependency registration, or an already assigned slot. A missing token affects only that Site. Once assigned, a job stays pinned to its original Site; preflight never suggests sending it elsewhere.

The plan is advisory: it uses the current ledger, verified operator registrations and reported capabilities. It neither reserves capacity nor proves that a registered ZIP still exists. State can change before submission, so the runner still validates each job.

For replica acceptance, check three things separately: (1) both runtimes report the pinned L1 build and pass capability parity; (2) send one fresh job over each of two distinct authenticated Site endpoints, pinning endpoint and build in the ledger, and verify each request ID, remote job ID, attempt ID when returned, request fingerprint, source hash, and observed stop before comparing results; (3) on a migration, read back known pre-cutover receipts and verify relevant state and storage separately. Running the parity checker with the same Site on both sides is a control, not evidence of a second live replica.

## Live acceptance (2026-12-12 JST)

The entries below are historical observations, not the current canonical build.

- L1 retained its existing private MCP runner and its original build `56dbb5ff8acfe7c9e526a461d56724b2680896101dc4107aa3e644316583c19b`; capabilities were checked again. Prior real L1 research job evidence remains in [the L1 batch record](../docs/RESIDUAL-RATE-L1-BATCH-JA.md).
- L2–L10 were released privately with verified build `a393a87267675cab553ec0c65ee21838791f74bc4f19f81859764f3ef9843ced`. Each returned a successful terminal result for a distinct small authenticated NumPy job. The owner service endpoint rejected anonymous callers; native MCP publication was verified separately. MCP connection availability in each client can lag publication.
- The durable dispatcher routed different requests to L4 and L6 and archived the separate results (13 and 5) with their digests. L10's initial result lookup timed out; its existing request receipt and result were recovered via the native MCP tool, with no resubmission.
- L1 can be included in a client registry via its separately authorized MCP OAuth endpoint. Do not send a Sites service token to `/mcp`. Each node admits at most one active job; neither a concurrency benchmark nor a tenfold CPU entitlement is claimed.

## Opt in to site-local dependency ZIPs
The fleet CLI can route an inline job with 1–3 ordered `dependency_ids`. Each is a lowercase SHA-256 content ID. List only ZIPs already verified on the **specific** Site in its private registry record. The ID is not a package name or a download request. For actual released examples and restore procedures, see [the research pack](../recovery/research-pack-20261212/README.md).

### Verified opt-in profiles on L1 v68

Both ZIPs were tested on the owner-only L1 build `a8db995fed08c4f0b9e81fa763e44b929080354c929ce404053160c78712caaf` (CPython 3.15.2/WASI, NumPy 2.5.4). They are not base packages, and sister-site registration, combined loading, or performance parity is not implied. Use the content ID only after checking registration on the destination site.

| Profile | Verified content ID (bytes) | Reproduce and check |
| --- | --- | --- |
| `cmaes==0.13.1` | `3a98e4b20d4865aebb48656d2513b3a35421e405bfd3b9e699ee4fa0369bf040` (50,217) | [Source ZIP recipe](../recovery/experimental/lx-cmaes/L1-LICENSE-FIX.md) and [live receipt](../docs/evidence/l1-cmaes-0131-license-fixed-canary.json): two-dimensional `CMA.ask/tell`, 128 objective evaluations; not all package APIs. |
| `lx_bootstrap.percentile_mean` | `6f0755f9ac0037a64edf547bf34b02e5d1e37d2767928ead8c6e1b2ded25fc1b` (46,343) | [Build and finite-output checks](../recovery/experimental/lx-bootstrap/FINITE-BOUNDS.md), [small fixture and guards](evidence/l1-bootstrap-finite-guard-20261212.json), [256 values × 4096 resamples](../docs/evidence/l1-bootstrap-4096-n256.json). Mean percentile interval only; this is **not** `scipy.stats`. |

Use `inputs.dependency_ids: [CONTENT_ID]` when calling the native MCP runner directly, or the batch job's top-level `dependency_ids: [CONTENT_ID]` with the fleet CLI. Use its `plan` step to inspect placement before submission. A registry entry is not an upload. Passing a profile on one site does not enable it globally.

Job example (replace the sample hash with your own content ID):
```json
[{"id":"emcee-smoke","code":"import emcee; print(emcee.__version__)","dependency_ids":["aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"]}]
```

Matching registry entry (replace the example origin/build/ID):
```json
{"L1":{"url":"https://l1.example.chatgpt.site/mcp","build":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","dependency_ids":["aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"]}}
```

- Only a separately authorized MCP endpoint is eligible. The owner service path is deliberately excluded for these jobs. Live capabilities must advertise the exact inline ZIP contract and sufficient slots; the runner decides whether the ZIP bytes actually exist. The CLI never assumes a registry entry provides an upload, and cannot independently attest that the site's files still exist.
- `packages` continues to check **base-runtime** capabilities, not packages imported from a ZIP. Declare the ZIP's content ID in `dependency_ids`, not in `packages`. The older single-site client is unchanged.
- Missing registrations keep the job unassigned. Once assigned, a busy retry rechecks the same site; a lost acknowledgement uses the same receipt. The requested dependency order must match the execution manifest before final collection. No fallback submits a job without its dependencies, and no host is switched after assignment.

The dependency dispatch integration check used the actual Ledger state machine with its calls delegated to the native L1 MCP connector. It submitted one emcee 3.1.6 job, accepted the pinned manifest, observed a stopped/succeeded result, and persisted that result in SQLite. The separate wire path of the standalone CLI with a user-supplied OAuth token was not exercised by this check.

### Preflight integration check

One mixed batch went through the Ledger and the authenticated native MCP connectors: Lark parsed `42` on L1, and emcee reported `3.1.6` on L7. Both terminal results included observed stop and were recorded with their digests. This checks placement and collection with real Sites, not standalone CLI OAuth, equal physical CPU allocation, or aggregate throughput.
