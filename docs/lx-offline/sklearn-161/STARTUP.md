# scikit-learn 1.6.1: reproduce the BaseEstimator startup inputs

This is a source-only subset, not a wheel or an import result. It targets
`from sklearn.base import BaseEstimator, clone`, not estimator training.
The dependency ZIP is separate. Do not mount both startup ZIPs together.

## Reproduce offline

Use a local [upstream 1.6.1](https://github.com/scikit-learn/scikit-learn/tree/1.6.1)
checkout, or the exact original startup ZIP. Pick new output directories:

```sh
python3 -IB build_startup.py /path/to/scikit-learn-1.6.1 from-source
python3 -IB build_startup.py from-source/original-startup.zip replay
cmp from-source/original-startup.zip replay/original-startup.zip
cmp from-source/portable-startup.zip replay/portable-startup.zip
```

The builder checks 35 upstream Git blob IDs before packaging and rejects any
different output SHA-256. The [combined input manifest](upstream-pins.json)
covers the 35 startup files and the 13 [native source pins](https://github.com/Unjuno/Lx/blob/4dc75da89dade6f1db636a8d52b55b6fcc14a08a/sites/l1/offline-expansion/continuous/sklearn-native-recovery/UPSTREAM-PINS.md)
with one shared license, 47 distinct inputs. The other 12 native files are
not placed in the startup ZIP. No package imports, compilation or guest
execution are required to produce these ZIPs.

| File | Entries | ZIP bytes | SHA-256 |
| --- | ---: | ---: | --- |
| original-startup.zip | 35 | 144605 | `e7aa61942c6fef186fcd44ab16bc919eb70bb41c845b57e28139ea3889b225b6` |
| portable-startup.zip | 35 | 144608 | `aa1461d097ba1d187aa8f274e2b198185fae1ae434153c9a23829c74964c0275` |
| [serial.zip](https://github.com/Unjuno/Lx/blob/4dc75da89dade6f1db636a8d52b55b6fcc14a08a/sites/l1/offline-expansion/continuous/sklearn-serial-deps/README.md) | 51 | 194430 | `40086b84f61d9376eb06cc953872483f3af632257d8e4e0831310b8e981e30b0` |

Reproduced with Python 3.12.16 and zlib 1.4. Inputs are sorted, timestamps
fixed at 1980-01-01, Unix file mode 100644, DEFLATE level 9. Other zlib
versions can encode different bytes. A mismatch is not an accepted rebuild.

## What changed, and what did not

The original ZIP recovers the exact historical source archive. Both source
and archive builds produced identical ZIP pairs; all ZIP members passed CRC.
The portable candidate changes only two Python files:

- `sklearn/utils/fixes.py` imports the real `scipy.stats` inside `_mode`.
  This does not implement stats, and calling `_mode` still requires SciPy stats.
- `sklearn/utils/_estimator_html_repr.py` reads the original 11,277-byte CSS
  via `pkgutil.get_data` instead of assuming a filesystem path.

The upstream `sklearn/base.py`, license, CSS and all other inputs are
unchanged. Passing the portable archive as an original input was rejected.
Use joblib 1.5.3 and threadpoolctl 3.6.0 with `JOBLIB_MULTIPROCESSING=0` in
the separate serial mount. A compatible NumPy and SciPy >=1.12 profile
(including sparse, sparse.linalg, linalg, special, optimize line search and
sparse.csgraph) and the matching five native helpers are still prerequisites.
Neither helper admission nor source reconstruction proves actual startup,
successful cloning, training, or deployment.
