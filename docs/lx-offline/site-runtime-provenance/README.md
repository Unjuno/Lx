# Future LX release: deployed runtime and storage provenance

This is an isolated, read-only **candidate**. It is not wired to a Site or MCP tool
and makes no claim about the artifacts, storage, runtime or #178 result on the
current v71. The prototype invokes the original published v58 ZIP loader against
small synthetic object bodies. This is not a live provider test.

## Provider evidence and the current gap

A private Sites deployment record identifies a deployment and its saved archive.
It does not independently show the active traffic or the bytes behind the Worker.
An archive checksum and a capabilities declaration do not enumerate the packaged
modules or read storage. A provider administrator with **existing
read-only access** can document the serving Worker version and settings through
[Get Worker Deployment](https://developers.cloudflare.com/api/workers/deployments/methods/get/)
and [Get Worker Version](https://developers.cloudflare.com/api/workers/versions/methods/get/),
and validate exact object bytes with [Get R2 Object](https://developers.cloudflare.com/api/r2/objects/methods/get/).
There must first be a trusted mapping from Sites release to the Worker version
and from the expected binding to that storage resource. Do not infer it from
their name, application logs, release label, public reconstruction or completion
percentage alone. These APIs are possible provider surfaces, not proof that the
current connector exposes those records. If a recognized authorized source
can't provide them, record "not verified"; do not request tokens, replace a binding,
or run a scientific result to fill the evidence gap.

## Why trace the real loader

The published [v59 archive descriptor](../../../recovery/v59/source/fixtures/site-wasi/runtime-archive.json)
and [suffix-overlay selection](../../../recovery/v58/source/fixtures/site-wasi/pinned-archive.mjs#L50-L65)
show why two identical decoded ZIP checksums do not identify the physical R2
inventory. The descriptor's Python direct second part is 15,943,649 B
(SHA prefix 56eec1a0); its overlay instead reads a 15,943,199 B
base second part (prefix c2acc384), and the loader inserts the pinned suffix.
Those are historical public values, not a statement about which mode v71 uses.

`observe_binding.mjs` wraps **the same existing binding and exact loader** and
verifies the full body of each allowed read as it flows through the normal
loader. It only returns completion when all three physical reads and both
decoded archives verified. No extra object reads, listing, writes, new storage
probe objects, guest, transfer or dispatch. Synthetic tests check direct and suffix cases,
expected read order, missing and short parts, full physical SHA, decoded SHA,
unavailable streaming digest, sanitized errors and unknown/unconsumed plans.
The build supplies both descriptors; do not accept a storage key, a URL, or
an archive specification from the request. Unsupported future layouts fail
closed rather than silently switching plans.

## Minimum integration for a separately approved next release

1. After completion of the final packaging steps, save a **detached** and
   private release manifest with exact source commit, serving build stamp,
   archive SHA/length, and byte SHA/length for the final Worker entry, metered
   WASM, loader, each shim and the archive descriptor. Capture the final
   artifact and not a build with a different timestamp or placeholder.
   Join it to the actual provider deployment record using the same immutable
   archive; avoid an archive hash that refers to a copy of itself within the
   archive. The build stage alone has no evidence about storage reads.
2. If the exact Site source uses this loader contract, integrate the observer
   behind the **existing owner-only authorization**, not an open route.
   Use the same binding the compiled loader uses, freshly (not a warm cache),
   and configure no new privileges, tokens, writes, background task, or
   guest. Return only the build digest, observation time, fixed public part
   roles, lengths, verified SHA-256 values, and fixed failure reason codes.
   Never expose artifact bytes, keys or bucket names, secrets, job results, or
   provider error text. Do not cache the observation. Traffic/version stability
   is an independent requirement: a read before submission cannot by itself
   prevent a deployment between the two.
3. On that exact candidate and in a separately approved preview, instrument
   authorization ordering (denied requests must read zero objects), the runtime
   resource limit and cold/second measurements. Pass only with fixed read
   set and correct part/final hashes, no R2 put/alternate storage, no guest,
   unchanged access controls and existing result APIs. The helper enforces
   24 MiB per physical part and 40 MiB total; elapsed time, CPU and memory
   inside provider Workers are **not** established by the Node fixture.
   Reuse the native streaming digest. No automatic probes on ordinary jobs
   or in continuous integration; CI may run the local fixture only.
4. For a user-authorized #178 run, verify the actual serving release and
   storage evidence in a stable deployment window first. Job acceptance,
   scientific correctness, observed stop, and two reads of the same saved
   result are separate gates. Failure or unverified rollout means no submit.
   Do not redeploy or resend by default.

## Local validation

    node --test docs/lx-offline/site-runtime-provenance/observe_binding.test.mjs

Node 24 executes the pinned historical loader, gzip and SHA-256, with a local
read-only fake R2 object store and a Node SHA-256-backed DigestStream adapter.
The tests perform no network calls. The next-version Worker route, private
authorization and active-provider artifacts/bytes are intentionally untested.
