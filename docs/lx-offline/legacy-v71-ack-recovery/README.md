# v71 source-only ACK-loss and archived-result readback

An independent check of the [fixed legacy NumPy/SciPy/pandas workload](../legacy-numpy-scipy-pandas/README.md), not another scientific run. The exact approved-site **source** `685e18134ccd34147fe5642e724baf42fcde4b73` is checked against its existing local Git object and its required local modules before the isolated harness runs. The 4,346-byte project is exactly `0666e8abfd6e47612e336355d1ae6687899b5bd1c572d9a3f7ab9f1e9b1df4a2`.

The harness discards a mock client's acknowledgment only after the project's accepted record has been written to **in-memory** simulated storage. It locates the original job from its request ID and independently prepared fingerprint using the read-only receipt tool. The fixture itself claims that already known job once, using a deterministic **JavaScript stub**; the recovery client never submits, dispatches, or continues. `inputs.retain_result: true` is set. After a simulated 72-hour clock advance, the independently opened receipt and two result calls return the same job, attempt and stored stub output. One original acceptance, claim, terminal and archive; no retry, compute guest or readback write. A wrong fingerprint and missing terminal both refuse; neither is permission to attempt again.

The pre-ACK fingerprint is computed from the exact wrapper and normalized payload, not from the dropped ACK. For this fixed request the only explicit input option is `retain_result: true`; do not add an explicit default, reorder multiple input keys, or substitute another request ID when recovering. The request ID is not part of the fingerprint but the receipt check requires the original ID as well as the exact fingerprint.

This is evidence about the **unbundled source contract**, not the source archive's compiled/deployed identity, actual R2, any live Site or authentic numerical output. The build label was supplied by the mock harness. Earlier numerical evidence for this project and any current Site proof belong in separate records.

## Read saved evidence only

From this directory run:

```sh
node mock_ack_recovery.mjs --verify-saved v71-ack-evidence-a
```

No repository, runtime or credentials are opened by saved verification. This validates the [start](v71-ack-evidence-a.started.json) and [terminal](v71-ack-evidence-a.terminal.json) records, not application execution.

For a deliberately new local **mock** trial only, prepare the pinned ZIP with the established project tool, then provide the verified owner-authorized source checkout and the exact ZIP via `node mock_ack_recovery.mjs --run-mock VERIFIED_SITE_SOURCE PROJECT_ZIP FRESH_LOCAL_PREFIX`. Existing trial prefixes are refused. This is never a production run command or permission to replay.
