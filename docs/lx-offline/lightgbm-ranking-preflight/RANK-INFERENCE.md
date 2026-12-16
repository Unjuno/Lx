# Unlabeled LambdaRank inference in offline LX

This path authenticates a retained LightGBM model from an independently pinned manifest and ranks new query lists. The inference schema accepts only ordered numeric features with no relevance labels. It validates the manifest SHA, model SHA/length, feature order, and original training provenance before importing model text. New query bytes and IDs need not match training. Output is stable on tied scores (input-document order within each query), with separate input, training, model and manifest SHA-256 values.

One actual WASI job used the original serial LightGBM 4.6.0 model with different, unlabeled query bytes and **no training**. It exited 0 with empty stderr, 43,894,731/100M fuel and the 96 MiB cap unchanged. The unchanged host model-text and Newton oracle exactly matched all seven scores and both rank lists:

| Query | Rank |
| --- | --- |
| unseen0 | newB, newC, newA, newD |
| unseen1 | newG, newE, newF |

The leaf scores were 0.7590166107719611 and -0.7073318187183188. Nine malformed or substituted inputs were rejected before deserialization in the host checks. The [original START](ranking-inference-original-started.json), [original terminal](ranking-inference-original-terminal.json) and [verification](ranking-inference-terminal.json) retain the exact receipts and independent parity. The fixture is synthetic and this is an offline native API bridge, not open hosted access or a quality claim. No model payload or private access references are published.

## Next grouped benchmark

[Microsoft Research LETOR 4.0 supervised MQ2008](https://www.microsoft.com/en-us/research/project/letor-learning-rank-information-retrieval/letor-4-0/) is a compact public research source: the published archive is about 15 MB, ~800 labeled queries, 46 features and five official query-level partitions. The source explicitly requires its dataset agreement; do not download/use/redistribute it until those terms and permission are established. No copies or derived data are included in this PR.

For a bounded integration fixture, predeclare Fold 1 QueryLevelNorm, 8 train/4 validation/6 test groups, 6 candidate documents per group and four predeclared features (BM25 and other columns fixed by official feature descriptions before outcomes). Keep entire query IDs strictly within their official partitions; remove documents shared across splits without relabeling, pick eligible queries/documents by fixed keyed ordering independent of relevance, and report any all-zero/undefined held-out NDCGs rather than selecting around them. Start by fitting/predicting against independent host LightGBM 4.6.0, with separate host NDCG@4 and input order/BM25 baselines. Final unlabeled guest receives only validated features and hashed manifests; host joins labels after prediction. Full dataset/generalization metrics and throughput are separate work. Check projected bytes and use safe project artifacts if ordinary 8 KiB workspace or 3,950 B stdout limits would be reached.
