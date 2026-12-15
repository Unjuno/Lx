# Bounded UMAP source-derived fit

This offline experiment is not public `umap.UMAP.fit` API compatibility.
It runs exact dense Euclidean neighbors, the P3 UMAP fuzzy graph kernel,
and selected original UMAP 0.5.7 serial optimizer source for a two-dimensional
random initialization. There is no JIT, approximate search, spectral init,
transform, densMAP, supervised target, or model persistence.
The default curve coefficients are fixed inputs, not fitted in WASI.

Provenance: UMAP commit 9fc083b71eb9c6879bf36aee9409bfa7d6881fe1.
Retrieve the exact `umap/layouts.py` and `umap/utils.py` blobs as
`layouts.upstream.py` and `utils.upstream.py`; build_layout.py verifies Git
blob IDs before extracting code. The port drops JIT in the selected serial
path and preserves the RNG's signed int32 return. The P3 reference mount
provides the separately pinned UMAP graph code and full original license.
Do not treat the P3 mount as a complete UMAP distribution.

Reproduce the host fixture and construct the read-only archive:
```sh
python3 -IB build_layout.py
python3 -IB package_fit.py /path/to/pinned-P3-mount.zip umap-fit.zip
python3 -IB fixed.py umap-fit.zip
```

The pinned 24×4 synthetic input produces 116 edges; independent scikit-learn
trustworthiness (k=4) initially 0.5261904762 and after fit 0.9791666667.
Reference is local host, not hosted Sites or full upstream package.
The optional separately authorized offline WASI run requires the pinned Pair A
and an unused journal folder. The runner refuses reused journal directories.
Pass is an observed clean terminal, exact input and edge count, and
independently recomputed trustworthiness of at least .95. Coordinate
difference and byte identity are reported separately, not assumed.

## Observed WASI result

One clean archived Pair A run used 378,426,721/650,000,000 fuel and took 3.418 s including compilation. Independent trustworthiness was 0.972619 (>0.95); within-guest repeated coordinates were equal, but host/WASI coordinates were not byte-identical. Verify the saved record without launching a guest: `python3 -IB verify_receipt.py run-A-umap-fit` (NumPy and scikit-learn required). No Sites change or public package import was tested.
