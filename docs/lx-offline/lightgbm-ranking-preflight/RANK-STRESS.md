# LambdaRank edge-case stress (verified offline WASI)

One genuine serial LightGBM fit on 24 ranked training rows in six groups. The second feature is constant; held-out data includes equal-scoring rows and an all-zero-gain query. The pinned WASI candidate and loader were unchanged, with a 96 MiB memory cap. The one guest exited 0 with empty stderr after 57,684,554/130M fuel.

* Ties retained input order exactly: `r2,r1,r4,r3` and `z1,z3,z2`. The independently checked first query NDCG@4 was 0.7363636171343382. The all-zero ideal DCG had an undefined NDCG (`null`) and was excluded from the mean, rather than silently counted as zero.
* Six malformed inputs were refused by the adapter: nulls in both columns of train and holdout, raw NaN and overflow. One direct bridge NaN input was also refused. This is a verified input boundary, **not** support for missing values or imputation.
* [Zero-instance admission](rank-stress-admission.json), [exact START](rank-stress-original-started.json), [exact original terminal](rank-stress-original-terminal.json), [separate host verification](rank-stress-terminal.json). Neither binary nor learned model bytes are included. No new guest, replays, external datasets, Sites or hosted CI were used to prepare this report.
