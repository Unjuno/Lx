# LX archived WASI: Student-t confidence interval

**The real `scipy.stats` API is blocked in this archived LX build.**
The pinned CPython 3.15.2/WASI guest imports SciPy **1.18.1**. Its direct
`from scipy.stats import sem, t` fails with `ModuleNotFoundError` whose
module name is exactly `scipy.stats`. The pinned archived integrated ZIP
contains zero `scipy/stats/` members; the six other surviving SciPy ZIP
variants inspected also contain none. This does not establish that an
individual downstream native module would suffice.

The separately labeled lower-level test actually calls
`scipy.special.stdtrit` in this guest. It is an available route for this
one formula, **not a replacement for `scipy.stats` or proof it works**.

## Fixed fixture

For `x = [2,4,5,7]`, compute the two-sided 95% Student-t interval for the
mean (df = 3), under the usual independent normal sample assumption.
The mean is 4.5 and standard error is `sqrt(13/12)`. The independent
reference uses an analytic CDF with `θ = atan(t/sqrt(3))`:

```text
CDF(t) = 1/2 + (θ + sin(2θ)/2)/π
```

Bisection of this CDF uses no SciPy. The measured results were:

| Route | Interval | Maximum absolute error against analytic inversion |
| --- | --- | ---: |
| independent analytic inversion | [1.1876048655821463, 7.812395134417853] | reference |
| archived guest, SciPy 1.18.1 `special.stdtrit` | [1.187604865582145, 7.812395134417855] | 1.7763568394002505e-15 |
| Linux host only, SciPy 1.17.0 `stats.t.interval` | [1.187604865582145, 7.812395134417855] | 1.7763568394002505e-15 |
| archived guest, SciPy 1.18.1 `stats.t.interval` | not reached: `scipy.stats` missing | not measured |

The lower-level guest acceptance tolerance is 5e-12. A local measurement
produced 479 B stdout, SHA-256
`9d9bb669dba74cee8aa219f7bb7cd6af046e9f004e50a15c52a039fa399c867a`,
exit 0, empty stderr, no trap and 318,994,721 fuel. The verifier succeeds
when it observes the expected **stats failure** and distinct **special
success**, not when it claims the blocked API succeeds.

## Reproduce

```sh
node verify.mjs "$ARCHIVED_LEGACY_RUNTIME"
```

Use the pre-existing offline runtime containing the exact gzip WASM and
research ZIP, original loader, and sibling shim pinned in the verifier.
No packages are installed, no alternative runtime is silently selected,
and there is no hosted call. This does not establish bootstrap intervals,
other distributions, missing-data handling, or any general stats API.
