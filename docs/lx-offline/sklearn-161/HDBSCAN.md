# HDBSCAN density clustering in offline LX

**Input and host-control checkpoint only.** No hdbscan 0.8.40 fit or
WASI execution is claimed by these preparation records.

The [legacy analysis](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_analysis.py)
fits [hdbscan 0.8.40](https://github.com/scikit-learn-contrib/hdbscan/tree/f0285287a62084e3a796f3a34901181972966b72).
The original [96-row example](hdbscan-job.json) asks for three dense
clusters with minimum size 10 and four neighbors. A second,
[shuffled 68-row example](hdbscan-noise.json) tests one compact group,
a surrounding ring, and four isolated observations. Labels are used
only for scoring, never for fitting.

## Source path

The [source pins](hdbscan-pins.json) cover the upstream Python fit,
Cython reachability, single-linkage and cluster-selection code, license
and version declaration. [Extraction](hdbscan_sources.py) keeps the
generic, dense, precomputed path and full hierarchy kernel. It removes
the vector variant and other metric backends, not the dense numeric
kernels. This is **not** the legacy automatic tree dispatch. Instead,
[the entry](hdbscan_job.py) calculates the dense Euclidean matrix with
scikit-learn 1.6.1, passes it to `hdbscan.HDBSCAN(...).fit`, and reports
the labels, membership probabilities and optional adjusted Rand index
(ARI). No Linux wheel, KD/Ball tree, out-of-sample prediction, sparse
distance matrix, branch discovery or UMAP is provided by this profile.

## Check inputs and references

From this directory, use the [classical project archives](CLASSICAL.md),
the [scoring sources](SCORES.md), and the pinned hdbscan checkout above.
`SKLEARN_SOURCE` must contain the pinned `sklearn/metrics/cluster` files.
`HDBSCAN_SOURCE` is the root of the hdbscan repository.

```sh
python3 -IB test_hdbscan.py "$HDBSCAN_SOURCE" "$SKLEARN_SOURCE" classical/project.zip classical/dependencies.zip
python3 -IB pack_hdbscan.py "$HDBSCAN_SOURCE" "$SKLEARN_SOURCE" classical/project.zip classical/dependencies.zip hdbscan-job.json --output density.zip
```

The packer accepts data, not user code: set `model` to `"hdbscan"` and
pass 4–128 distinct rows of 1–8 finite numeric features in `points`
(magnitude ≤10⁸). Use integer `min_samples` in 1…n−1 and
`min_cluster_size` in 2…n. Optional `truth` contains one label −1…127
per row. The JSON limit is 64 KiB. Inputs must remain distinct when
evaluating Euclidean distances; the guest rejects numeric collisions.
The full distance matrix uses quadratic memory, so these are ceilings,
not a promise of execution for every dataset.

[Host controls](hdbscan-preflight.json) use the separate scikit-learn
1.8.0 brute-force implementation as a comparison only. Its
`min_samples` includes the sample itself, so the control uses one more
than the contrib package. Both examples matched their expected
partitions (ARI 1). Each packer run reproduced the same ZIP bytes, and
each control rejected nine bad inputs and six corrupt responses.

[The independent checker](verify_hdbscan.py) counts matching observation
pairs directly and reconstructs all 164 fixture probabilities. For each
pair, its mutual-reachability distance is the maximum of the two core
distances and the Euclidean distance. The checker sweeps the complete
graph in distance order. In these two examples only, every inlier group
forms before a cross-group edge and has no split into two surviving
groups. The noise points detach before the real groups separate. If
point i first joins a component of sufficient size at distance tᵢ, its
probability is min(tⱼ)/tᵢ within that group; noise gets zero. The
checker verifies the geometric assumptions rather than applying this
formula to arbitrary data. For other inputs it checks structure, ranges
and ARI when ground truth is present, not the entire clustering.
