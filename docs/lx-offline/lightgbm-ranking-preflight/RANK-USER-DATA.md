# Data-only LambdaRank in offline LX

Use the exact `lx-lightgbm-lambdarank-table-v1` UTF-8 JSON schema: `{schema, columns, train, holdout}`, with queries `{id, rows}` and rows `{doc, features, grade}`. The [merged example](merged-table.json) was run end to end; the pairs example is host-checked and staged only for this new data route. Supply independent query-level splits. The adapter rejects shared query IDs and shared train/holdout document IDs before model loading or fitting. It can't detect copies with renamed IDs or feature engineering that already used holdout data.

The fixed serial LightGBM 4.6.0 LambdaRank objective receives training-only rows and contiguous group sizes. The fit output contains score and leaf ID vectors, stable document ranks (ties retain input order), per-query NDCG@4 and mean across queries with nonzero ideal gain. Grade 0–3 and finite dense numeric columns only. The portable model manifest binds the complete input byte hash, column order, format, objective, byte length and model SHA-256; the separate reload checks these and uses the same authenticated inputs through read-only workspace files.

## Evidence

The original [fit START](ranking-user-data-fit-start.json) and [fit terminal summary](ranking-user-data-fit-terminal.json) retain immutable references to the source run. The [payload-redacted original fit terminal](ranking-user-data-fit-original-terminal-redacted.json) omits only the encoded trained model, not results, and retains its exact original SHA-256. The complete original was recovered and checked privately. The [reload START](ranking-user-data-reload-start.json), [original reload terminal](ranking-user-data-reload-original-terminal.json) and [independent comparison](ranking-user-data-reload-terminal.json) preserve the unmodified reload evidence (no model payload).

| Held-out query | Scores in input order | NDCG@4 |
| --- | --- | ---: |
| held0 | 0.7590166107719611, −0.7073318187183188 | 0.6309297535714575 |
| held1 | −0.7073318187183188, 0.7590166107719611 | 0.6309297535714575 |
| held2 | 0.7590166107719611, −0.7073318187183188 | 0.7098097413968655 |

Mean NDCG@4 was 0.6572230828465936. The one-shot fit (59,924,102 fuel) and a separately authorized fresh reload (44,744,024 fuel) exited 0, empty stderr, unchanged 96 MiB memory cap. Independent model-text and mathematical Newton/DCG checks matched the scores, ranks, leaves and full score metric object exactly. No training call occurs during reload. Both runs used the durable launcher `run-ranking-user-data-durable.mjs`; do not replay without a known terminal and new authorized job.

## Practical limits and next change

* The verified full run covers one fixed one-tree stump on a synthetic dataset (six training queries, 24 rows, one feature and three two-item evaluation queries). It measures NDCG@4, not real-query utility, fairness, latency or portability to different runtimes. A next benchmark should use public labeled groups, at least four candidates per held-out query, multiple feature columns and realistic train/test group sizes.
* The adapter bounds 32 finite dense numeric columns, 1,024 training and 128 held-out rows; the current fixture launcher pins two specific inputs with a stricter 8 KiB per input file, 8 KiB portable model and 3,950 B returned response. The verified bridge is not a generic hosted upload endpoint. Promote a separate bounded binary/project artifact result channel before claiming user-scale runs.
* Reload is deliberately exact-table verification, not new unlabeled inference: it binds every input byte including test labels. A production-oriented extension should add distinct, feature-schema-checked prediction manifests and test them independently, rather than weaken exact replay. Digests prove consistency with retained inputs, not authenticity if the caller replaces both the manifest and artifacts.
* The split is provided, not generated or tuned. Add disjoint grouping for legitimate shared documents or query families only with explicit provenance semantics, and preserve holdout isolation. Do not claim full LightGBM ranking features: categories, custom gains/weights, multiple boosting rounds in this route, ranking objectives besides LambdaRank, distributed training, arbitrary models, and Sites parity were not tested.

Sources and receipts only; no original model payloads, WASM, private access references, or Sites deployment.
