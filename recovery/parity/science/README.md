# Three small L1 scientific checks

These are deterministic, synthetic workloads for the **default Python WASI**
profile. No data files, dependency uploads, installation, or external service
are needed. Each file is a separate job.

| Source | Operation | Analytic check |
| --- | --- | --- |
| `tree_attribution.py` | Small scikit-learn decision tree, then exact two-feature Shapley attribution of the **predicted class** with zero baseline | Four unseen inputs classify as 0, 0, 0, 1; both singleton coalitions produce 0; each contribution is 0.5 |
| `fixed_clusters.py` | SciPy `kmeans2` with fixed centers, cross-checked by `vq` | Centroids (−3, 0) and (3, 0); labels 000111; squared error 8 |
| `bounded_optimum.py` | SciPy `fminbound` on 4(x−t)²+5 for x in [0, 1] | Interior and boundary minima (0.25, 5) and (1, 6); tolerance 1e-6 before rounding |

This is **not** a test of the SHAP package, UMAP, HDBSCAN, or a general
constrained optimizer. The fixed samples do not establish large-data capacity.

For an approved test, send the complete source once with `runner_submit_site_wasi`,
a fresh request ID and default inputs. Read the original job with `runner_result`.
If its status is unclear, look up the existing receipt; do not submit it again.
Check the source digest, expected runtime build, terminal successful stop, empty
stderr and intact capture independently before interpreting the result.

Save only the decoded stdout bytes, including the final LF. From this directory:

```sh
python3 -B -m unittest test_science
python3 -B check_science.py tree_attribution < raw-stdout
```

Use the corresponding filename stem for the other two cases. The checker is
stdlib-only and verifies exact numerical output, **not** job identity or deployment.
