# Cluster agreement on the legacy 96-row datasets

**Offline WASI pass.** Both fits and all positive and negative scoring checks
passed in [one new execution](scores-receipt/terminal.json) with an
[exclusive start](scores-receipt/started.json). It used 547,645,736 of
650,000,000 fuel and took 4.609 s including module compilation. No hosted claim.

| Rows × features | Sum of squared errors | Adjusted Rand | After six label changes |
|---|---:|---:|---:|
| 96 × 2 | 8.11395299 | 1 | 0.81803918 |
| 96 × 6 | 16.51159686 | 1 | 0.81803918 |

These tests reuse the inputs from the [analysis checks](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_analysis.py).
They test **KMeans and cluster scoring**, not HDBSCAN or UMAP. No Site or
production account was changed.

- No explicit centers are supplied: scikit-learn 1.6.1 initializes each fit
  with k-means++ in the guest, using a single restart and seed 8 or 11.
- For each 96-row input (2 or 6 features), check the training residual,
  the three held-out centers and every derived cluster label up to a
  permutation. Check adjusted Rand on the fitted labels and on labels
  with six deliberate errors.
- On the perturbed labels, verify the contingency table, pair confusion
  matrix, adjusted Rand index, Rand index and squared Fowlkes–Mallows
  score. The [independent oracle](scores_oracle.py) enumerates all 4,560
  unordered pairs for all six label permutations; the guest uses the
  original scikit-learn functions with the runtime's SciPy sparse matrices.
- [Upstream pins](scores-pins.json) cover the cluster initializer and
  scoring module. The [packer](pack_scores.py) retains six unmodified
  functions including their decorators, not the full metrics namespace.
  It does not provide adjusted mutual information.

## Run offline

Use the [classical setup](CLASSICAL.md) and the exact metered link recorded
in [link-result.json](link-result.json). Both the new project ZIP and
unchanged dependencies ZIP must be supplied. The test checks their hashes
and validates them with the same LX project bootstrap as the original cases.

```sh
python3 -IB scores_oracle.py
python3 -IB pack_scores.py "$SKLEARN_SOURCE" classical/project.zip scores.zip
node run_classical.mjs scores "$LX_REPO" "$PAIR_A_DIR" link scores.zip classical/dependencies.zip my-score-run
```

The last command is a dry run. Add `--run` only for a new authorized
execution. Do not repeat an attempt without a confirmed terminal receipt.
For the two earlier classical receipts, the
[original runner](https://github.com/Unjuno/Lx/blob/bbb2d2f19b06b7d148c67a9c53af1a952dee1eca/docs/lx-offline/sklearn-161/run_classical.mjs)
has SHA-256 `c527f60c16cb67776dfc0078aa3339f830aead1a83d7835e9cd207bdcd757d82`.
The extended runner retains the same project, dependency, generated-program
and expected-output digests for those two cases.
