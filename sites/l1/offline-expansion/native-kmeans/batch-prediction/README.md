# Single-job KMeans batch prediction

With one freshly fitted real scikit-learn model and 17 new rows, one batched prediction and 17 one-row predictions matched the exact independent oracle. The same isolated guest performed both arms. Measured prediction sections used 27,298 vs 418,396 fuel (93.48% fewer in the batched section); [full execution](kmeans-batch-terminal.json) used 569,006,457 of 650M fuel including both arms, exit 0, no stderr, 96 MiB cap. This does not measure a 93.48% reduction of the full job, cross-job sharing, or hosted performance.
