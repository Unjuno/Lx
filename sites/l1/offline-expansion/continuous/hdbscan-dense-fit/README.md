# Dense HDBSCAN fit: offline LX source port

**ラベルを与えずにクラスタを推定しました。** 旧版の96点では3群・ノイズ0、順序を変えて外れ値を加えた99点では3群・ノイズ3。独立した参照実装との調整ランド指数（ARI）はどちらも1です。これはLX向けに移植した限定的な計算経路の記録で、元のパッケージ全体やSitesの検証ではありません。

**What was fitted.** [fixed.py](fixed.py) reproduces the [legacy input](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_analysis.py) (seed 8, 96×2, three Gaussian groups, minimum cluster size 10, four non-self neighbours) plus a separate seed-13 shuffled 99×2 case with three distant outliers. Only features and size parameters enter the fit. The independent [reference](reference.py) checks scikit-learn 1.8.0 brute-force HDBSCAN against ground truth; its `min_samples=5` includes the observation itself. The two input matrices match those references by SHA-256 over row-major little-endian float64 values.

| Local guest case | Clusters | Noise | ARI vs reference | Strength checks |
| --- | ---: | ---: | ---: | --- |
| 96 rows | 3 | 0 | 1 | All 96 values, rounded to ten decimals, maximum absolute error 4.98×10⁻¹¹ |
| 99 rows | 3 | 3 | 1 | Exact noise mask and total membership strength within 10⁻⁹; no individual strength claim |

**One guest, two fits.** [Terminal](terminal.json), [pair A](../EXACT-RUNTIME-MATRIX.md), exit 0, no trap, empty stderr; 112,634,348 / 650,000,000 fuel, 1.485 s local including module compilation. The output was 1,866 bytes. Host checks separately covered 16 shuffled outlier cases (ARI 1; maximum strength error 8.27×10⁻¹³ or less), plus 12 rejected inputs. Cluster persistence was range-checked, not independently reproduced. No hosted test, deployment or CI is claimed.

## Scope and reproducibility

The API is `lx_dense.fit_dense(X, min_cluster_size=10, min_samples=4)`. It returns labels, membership strengths and persistence. [build.py](build.py) derives a dense NumPy port from [hdbscan 0.8.40](https://github.com/scikit-learn-contrib/hdbscan/tree/f0285287a62084e3a796f3a34901181972966b72). It retains the source's mutual reachability, minimum spanning tree, linkage labelling, tree condensation, stability, EOM selection and membership code. Selected Cython declarations are removed, pointer views alias the actual arrays, and numeric casts are made explicit. [fit_dense.py](fit_dense.py) is the appended LX input adapter, not a standalone package. The ZIP includes the BSD-3-Clause licence and pinned provenance.

This is **not** the upstream `hdbscan.HDBSCAN.fit` class, its compiled Cython extensions, scikit-learn in the guest, a UMAP embedding, or a general ABI port. Dense finite Euclidean data only; 4–128 observations, 1–8 dimensions, magnitudes ≤10⁶, pair separation ≥10⁻¹⁰. Dense temporary storage grows quadratically in rows. Only the two stated shapes and fixtures have guest evidence. No assurance for ambiguous ties or arbitrary data.

From this folder:

```sh
# Standard library only; verifies saved identities and results, no guest.
python3 -IB oracle.py

# Source checkout at the commit above. Only files in sources.json are read.
python3 -IB build.py "$HDBSCAN_SOURCE" density.zip
# 29,812 bytes; SHA-256 577bc3d0cba6a3a06a6a703a97bfd080cb303ef61d7709b586af9113806a40ed

# Host-only checks: Python 3.12, NumPy 2.3.5 and scikit-learn 1.8.0.
python3 -IB reference.py | cmp - reference.json
python3 -IB reference.py density.zip
python3 -IB fixed.py density.zip | python3 -IB oracle.py --host
```

For a separately authorised fresh local guest with the exact archived pair A and Node.js 24: `node run.mjs "$PAIR_A_DIR" density.zip "$NEW_DIR"`, then `python3 -IB oracle.py "$NEW_DIR/terminal.json"`. A start marker without a terminal is an unknown outcome; do not automatically replay it.
