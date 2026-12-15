# Continuous Sobol-index calculation for the fixed linear model

This reproduces the numerical acceptance of the [legacy engineering case](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py): two independent uniform inputs on [0,1], model `Y = x + 2*y`, 512 base rows and **2,048 model evaluations**. The exact first-order and total-effect indices are both `[1/5, 4/5]` because the input contributions have variances 1/12 and 4/12 and there is no interaction.

**Neither the original scrambled Sobol sampler nor SALib ran.** A fixed four-dimensional Halton sequence with bases 2, 3, 5 and 7 supplies the two independent-coordinate blocks A and B; each row uses A, both one-column swaps and B. This is a deterministic sample replacement, not the same old sample coordinates or RNG. The code evaluates the centered first-order covariance and the squared-difference total-effect estimator, normalized by the pooled A/B population variance.

| Measure | Observed LX WASI indices | Max absolute error from [0.2, 0.8] |
| --- | --- | --- |
| First order | [0.201328289, 0.809079169] | 0.009079170 |
| Total order | [0.202069714, 0.808575405] | 0.008575405 |

Both are inside the legacy **±0.04** tolerance. The [one archived local LX WASI run](archived-wasi.json) matched a separately implemented exact-integer Halton/estimator oracle to **1.11e-16**. Actual stop was normal (exit 0, empty stderr), **38,569,222 fuel** and 0.894 s, stdout **203 bytes** SHA-256 `3b10a18890f0dbfa79f0cfdb5ad1deb255bd137fbe77f293a15f7540c7d6d4b1`. Host tests 5/5 verify the 2,048 distinct call coordinates and crossing layout, analytic tolerance, affine invariance, rejection of invalid/constant outputs, and a standalone CLI with third-party packages disabled.

```sh
python3 -B -m unittest -v test_wasi_continuous_sensitivity
node verify_archived_wasi.mjs "$ARCHIVED_CHECKOUT"
```

The second command requires an already-present pinned archived checkout, refuses changed runtime/source bytes, and starts one local guest. No downloads, Sites calls, hosted CI or current runtime were exercised. No confidence intervals, second-order indices, dependent inputs, arbitrary models or SALib API compatibility are claimed.
