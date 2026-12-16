# Weighted sparse Complement Naive Bayes (offline LX candidate)

Original scikit-learn 1.6.1 ComplementNB and upstream BaseNB/BaseDiscreteNB and target binarization, extracted as exact source bodies from pinned blobs. Uses real SciPy CSR and logsumexp, not a replacement classifier. The synthetic weighted fixture fits 7 examples in 3 imbalanced classes, compares original norm=False and norm=True for dense and compressed sparse row inputs, verifies 6 held-out documents including empty and smoothed training-unseen counts, and checks that negative fitting counts and wrong prediction shape are rejected. Output from this probabilistic API is not a claim that scores are empirically calibrated.

The independent 60-digit Decimal oracle explicitly counts each class's complement, smooths by feature, normalizes the posteriors and checks all weighted counts, coefficients, probabilities and labels. Host: 204 numeric comparisons, two refusals, maximum absolute error 5.55e−16. Host versions are identified separately from the WASM runtime. No fit on held-out data. No broad Naive Bayes or arbitrary sparse format claim.

Strict zero-instance admission for the unchanged existing WASM and exact archive passed with 650M fuel cap, 42 imports and [640,1536] memory pages. No scientific guest, native build or Sites changes yet.
