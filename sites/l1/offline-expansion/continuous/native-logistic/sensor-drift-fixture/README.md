# Synthetic sensor-drift study: bounded local WASI acceptance

Genuine scikit-learn 1.9.1 binary LogisticRegression with L-BFGS-B on the exact LX 140-registration pair: fixed six-feature dense data, 192 training rows, 64 later-batch rows. One fresh guest, 13 iterations, exit 0, no stderr, 24.339 s, 593,305,008 of 650,000,000 fuel, memory cap 96 MiB (not peak usage). All 64 labels matched the independent Decimal oracle, maximum probability difference 1.49e-7.

| Held-out metric | LX fit | Intercept-only reference |
| --- | ---: | ---: |
| Accuracy | 33/64 | 33/64 |
| AUC | 0.615836 | 0.5 |
| Brier score | 0.254678 | 0.286892 |
| Log loss | 0.705471 | 0.774628 |

Better scores for probability prediction do not imply improved accuracy. The data are synthetic, with a temporal holdout; these results do not qualify another solver, scale, dataset, or hosted deployment. The pinned runner, reference, input, and terminal receipt are available here; separately acquired verified WASM/ZIP are still required.
