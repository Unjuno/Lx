# LX LightGBM 4.6.0 LambdaRank (offline WASI)

Original upstream C API, serial LambdaRank objective, and a bounded Python bridge. The bridge sets and reads back cumulative query boundaries before training. Scope: dense finite numeric features, grades 0–3 and bounded groups with exact row sums. No categorical, distributed, arbitrary-model, or broad Python API parity; no production change.

## Reproduce and audit

* [Provider recovery](PROVIDER-RECOVERY.md) and [staged build](PROVIDER-STAGES.md): official source and SDK pins; 31 historical objects matched across four measured, recovered stages. Git carries exact digest-only provider receipts.
* [Link/admission](lightgbm-providers-1797398543964-rank-link-terminal.json): 263 unchanged CPython runtime inputs plus all 31 providers, one link. Exact 42 typed baseline imports, 40–96 MiB unchanged cap, expected exports and no implicit start. Meter covered 44,462 function entries and 36,364 loop headers. [Zero-instance admission](rank-zero-instance-admission.json) pinned the loader and fixture.
* [Fit and fresh reload](RANK-GUEST.md): the independent Newton/DCG oracle and direct model-text stump parser verify scores, leaves and held-out ranking. [Fit terminal](lightgbm-providers-1797398543964-rank-fit-terminal.json); [original fit receipt, with the two embedded compressed model payloads omitted](lightgbm-providers-1797398543964-rank-fit-original-terminal-redacted.json); [exact original reload receipt](lightgbm-providers-1797398543964-rank-reload-original-terminal.json). The unchanged original fit receipt was verified byte-for-byte in private storage. Neither WASM nor model payloads are included here.

| Same ordered 24 training rows, different groups | x=0 score | x=1 score | Leaf IDs | Held-out NDCG |
|---|---:|---:|---|---|
| 12 pairs | −0.7589961876482646 | 0.7589961876482646 | 0, 1 | 1, 1, 1 |
| 6 groups of four | 0.7590166107719611 | −0.7073318187183188 | 0, 1 | 0.6309297535714575, 0.6309297535714575, 0.7098097413968655 |

Both guests exited 0 with empty stderr. Fit consumed 74,958,973/130M fuel; fresh model-only reload consumed 44,733,185/100M. Predictions, leaves, NDCGs and both full model hashes matched exactly after reload without retraining. This fixture proves genuine learning dependent on groups, not performance on external datasets. Sites, existing profiles, and XGBoost are unchanged. No hosted CI or deployment claimed.
