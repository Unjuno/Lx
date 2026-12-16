# Serial Euclidean hot loop: compiled host evidence

[Result](host-aot-result.json): 1,176 graph edges (order and weights),
768 signed RNG draws and all 80 epochs matched. Starting each epoch
from identical state, the coordinates, RNG state and schedules were
bit-for-bit equal to the pinned upstream routine with precision made
explicit: float32 squared distances and coordinate differences,
double coefficients and sums before storing each result in float32.

The raw NumPy-scalar execution is not bitwise equivalent. It failed
the original coordinate comparison; no tolerance was widened. At
the same curve coefficients its end-to-end trustworthiness was
0.9497159091, versus 0.9504261364 for the compiled path. The compiled
embedding reached three clusters, zero noise and ARI 1.0 with the
scikit-learn 1.8.0 brute host control. The host detector is not the
contrib HDBSCAN runtime verified in [PR #52](https://github.com/Unjuno/Lx/pull/52).
The old setup test uses the unrounded output of SciPy curve fit and
has its own receipt; the A/B test pins two decimal literals exactly.

With Cython 3.3.0, a C compiler and Python 3.12 development headers,
build in a fresh scratch copy of this directory:

```sh
python3 -B -m cython -3 _umap_epoch.pyx
cc -shared -fPIC -O2 -ffp-contract=off "$(python3 -IB -c 'import sysconfig; print("-I"+sysconfig.get_path("include"))')" _umap_epoch.c -o _umap_epoch.so -lm
python3 -IB test_aot.py /path/to/umap-0.5.7
```

No binary is included. This is host evidence only. A new WASI link
and admission must independently verify sizes, fuel, memory and
offline output for the composed workflow. The original HDBSCAN
reference module occupied 33,168,028 bytes and its historical
96-row fit used 542,634,511 fuel; those are not composed measurements.
