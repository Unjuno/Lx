# Genuine offline LightGBM LambdaRank: one vs four rounds

LightGBM 4.6.0, serial WASI, unchanged learner math. Both runs used the same depth-1 GBDT parameters and learning rate 0.25. The fixture uses eight disjoint training queries × four rows and three held-out queries × four rows, two finite factors, grade 2x+y and table SHA-256 `8f05c21e8a05ebf696d5a9b000f024defd32b27835cea21ca68e1795d72b8d97`. No external dataset.

| Phase | Actual work | Fuel |
|---|---|---:|
| Fit | One guest, one-round and four-round models fitted and scored. Nonconstant tree counts 1 and 4. | 71,209,010 / 160M |
| Fresh reload | Different guest, exact original model bytes, no training call. | 44,985,531 / 100M |

Both exited normally, no trap or stderr. The independent host oracle parsed the exact numeric trees, matched per-tree leaf IDs and stable per-query ranks exactly, and matched summed scores within 5e-13. Held-out macro NDCG@4 was 0.94514925635188 and 1.0 respectively, delta 0.05485074364812004. Fresh reload matched the fit's scores, leaves, orders and NDCG. This fixed synthetic case establishes multi-round execution and model reuse, not general ranking improvement, arbitrary model support or hosted parity.

Zero-instance admission verified exact metered runtime `afd877923dbd25e5a692e343a8088d6b662ff853652169f36718caea262f1ddb`, unchanged loader, 42 WASI imports and 96 MiB maximum. Swapped model pins were refused without instantiation. Fit original START: `3819b3ad10e186a1d9f0ffaa13fcd8b3b66b0f0b`; reload original START: `8b6cde41298f32eb453b8e2d84a585cbbe368bf2`. Exact original fit terminal SHA-256 `1f55bc8c85e9c31562a1c3a3bd36acbc4eb6a5d2565b7ce0bb37bd91a6ea0e3a`; archived public fit terminal deletes only the two compressed model fields and reserializes stdout. Immutable exact reload terminal SHA-256 `c3eb0a9badb3b6d41f36167a7b596fab921f0986c3156ca970a98bac03fc2f37`.

Source-only. Run `verify-ranking-ensemble.py` against the authenticated unredacted fit terminal and `verify-ranking-ensemble-reload.py` against that terminal and the exact reload terminal for independent replay of verification, not training. No binaries or model payloads included. Never launch a guest without a distinct durable START; do not replay unknown executions.
