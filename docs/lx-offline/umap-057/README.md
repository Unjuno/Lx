# UMAP-to-HDBSCAN in LX: host checkpoint

This is a scoped **host-only prototype**, not evidence of a WASI guest,
full UMAP package compatibility, or a Site deployment.

The [legacy workflow](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_analysis.py)
embeds 96 six-dimensional observations with UMAP 0.5.7 and clusters
the two-dimensional result with HDBSCAN. The version-pinned extractor
keeps UMAP's exact small dense neighbor search, local bandwidth search,
membership strengths, epoch schedule, signed Tausworthe draws, and
serial Euclidean layout. The adapter reproduces the default fuzzy
union on a bounded dense matrix and the random initialization path.
It removes Numba decorators and runs serial Python, not a Numba shim.
Differences in dtype handling, fast-math and sorting prevent any claim
of bit-for-bit equivalence with the full JIT build.

The host detector is scikit-learn 1.8.0 HDBSCAN in brute-force mode
with one more neighbor to account for counting the sample itself.
It is a **control only**. The offline LX dense contrib HDBSCAN 0.8.40
fit is verified independently in [PR #52](https://github.com/Unjuno/Lx/pull/52);
the embedding has not yet been passed to that guest.

With Python 3.12, NumPy 2.3.5, SciPy 1.17.0, scikit-learn 1.8.0 and
[the pinned UMAP source checkout](https://github.com/lmcinnes/umap/tree/9fc083b71eb9c6879bf36aee9409bfa7d6881fe1):

```sh
python3 -IB trust_check.py
python3 -IB host_fixture.py /path/to/umap-0.5.7
```

The host fit uses UMAP's original `find_ab_params` with SciPy.
The resulting 96×2 points must have trustworthiness >0.90 using five
neighbors (verified separately from scikit-learn), and three clusters
with ARI >0.95 against the historical labels. No labels are used to
construct the graph or optimize layout.

The next step is a serial AOT layout kernel preserving signed RNG and
edge order. Compare in a host control before building a metered WASI
guest. The legacy fixture uses spread 1 and min_dist 0.05; a runtime
profile can pin those fitted coefficients, but must not advertise
general curve fitting without a working optimizer. Neither PyNNDescent,
spectral initialization, densMAP, arbitrary distance metrics, nor
out-of-sample transform is in scope.
