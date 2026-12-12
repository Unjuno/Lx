# L1 checkpoint budget: staged acceptance plan

The short control in `l1-checkpoint-restart-20261212.json` used a 20,000-step full run (44,293,212 WASM fuel; 6.81% of the 650M budget), so it is not evidence for jobs beyond one budget.

Use the same deterministic modular recurrence `v <- (48271*v + 17) mod 2147483647` starting at 42. Independently exponentiating the affine transformation verifies positions / values: 1,800,000 / 793410659; 3,600,000 / 867538468; 5,400,000 / 557842663. The source declares total 5,400,000, segment 1,800,000, integer constants and format version; the canonical-spec SHA stays fixed across stages. Each checkpoint records exact position and value, canonical JSON SHA-256 and pinned L1 build.

1. Run only the first segment via authenticated L1 MCP. Verify source identity, authentic tool receipt, successful normal exit, separately observed stop, complete UTF-8 output, exact expected result, and observed fuel at most 450M. On failure, no replay or later segment. Commit the tested source recipe and checked checkpoint in the Lx branch and read back. No private credentials, IDs or data.
2. An independent later turn reopens that exact commit, checks checkpoint hash/spec/build/expected position and value **from the persisted record**, then proceeds with segment 2 only. Repeat for segment 3 in another turn.
3. Report per-segment fuel and measured total separately; do not claim equivalence to an observed over-budget single job. Do not intentionally run a job expected to exhaust its budget. This tests application-level state under known synthetic inputs, not arbitrary process restoration, real workload throughput, or file transfer.
