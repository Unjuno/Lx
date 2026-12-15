# Scoped scikit-learn finiteness extension

One original scikit-learn 1.6.1 `_isfinite` built-in passed the 12 float32/float64 finite/NaN/infinity checks from an independent sklearn 1.8 host oracle. Both types returned `[0,1,0,2,2,2]`. One clean offline WASI call, 98,080,499/150M fuel, 1.102 s including compilation. See [terminal receipt](import-guest-1/terminal.json), [object build recipe](build_gate.sh) and [link receipt](link-result.json). The confirmed object SHA256 is `f08a4b9d38220631d4155b1c49dcb25cea9e7eb44a837650b2c92b09e6ff309a`. Upstream sources here are accompanied by `COPYING`.

The test verifies only an isolated upstream extension and asserts neither top-level `sklearn` nor `sklearn.utils` loaded. No estimator, UMAP or Sites claim; no binaries redistributed.
