# Project CLI acceptance: a new blending LP

The [offline project CLI](../PROJECT-JOBS.md) accepts this two-variable bounded LP, not a replay of the freight cases. Minimize `3x+2y` with `x+2y>=7`, `3x+y>=8`, and each variable in `[0,8]`. At the intersection, `(x,y)=(9/5,13/5)` yields `53/5`. The independent rational dual multipliers `(3/5,4/5)` are nonnegative, exactly reproduce both objective coefficients, and give the lower bound `(3/5)·7+(4/5)·8=53/5`.

The [model](blend.json) and [proof](blend.certificate.json) have SHA-256 `c26245b63cdb9e0003e35e98d8bc6d8b7df1990796cbef6cc7b7f187139f6e03` and `4f27c5724d2868665c2624968f96c30d81b25fdaea9e26001167a2cc84f4b5fd`. The positively authenticated frame is 188 bytes, SHA-256 `7ab86b41c114c97fda3d5c496935e95ebd6ddb2850748c4da82fb1a5962d8346`. The runtime and launcher use the existing admitted exact bytes. Actual preflight instantiated no guest and a fresh request ID was staged without a claim. The independent preflight returned bound `53/5`.

For an authorized real CLI acceptance, run once, wait for a terminal, then run the read-only `result` command twice in separate processes. Require both recovered outputs and exact-certificate reports to agree, and the persistent claim, guest START, terminal and stdout identities to remain unchanged. Never replay the run under a different ID to conceal uncertainty. No deployment, network use, or solver changes are involved.

## Actual project-file acceptance

The fresh `blend-accept-01` request ran once through `project_jobs.py run`. [Request](blend-request.json), [claim](blend-claimed.json), [START](blend-started.json), [terminal](blend-terminal.json) and [stdout](blend-stdout.jsonl) are exact captured bytes. Genuine WASI HiGHS exited 0, with no stderr or trap, and independently certified the exact optimum **53/5** at `(9/5,13/5)` within the verifier's numeric tolerance. Elapsed time 315.476 ms, 53,530 entry/loop fuel ticks, 2,097,152 bytes of final Wasm linear memory.

Two later standalone `result` subprocesses returned the same [readback](blend-readback.json), SHA-256 `22fe653534319461347a132f297269f73b90f38bb8f80232f0803254f5c68588`. All 11 persistent files had the same [fingerprint manifest](blend-journal.sha256) before both reads, after the first, and after the second, SHA-256 `4c8472c7e49aa7a1117d6eeab402b551cd8c7154ec79659d01530a25ca39f08d`. Both reads verified the certificate without launching a guest. The worker had stopped; the request was not repeated. The legacy Python profile and Sites were unchanged.
