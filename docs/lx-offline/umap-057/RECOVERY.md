# Recovery without rebuilding the old classical runtime

All 75 required source files were recovered from pinned upstream Git
blobs for scikit-learn 1.6.1, HDBSCAN 0.8.40 and UMAP 0.5.7. The six
LX support files came from LX commit
[`4dc75da8`](https://github.com/Unjuno/Lx/tree/4dc75da89dade6f1db636a8d52b55b6fcc14a08a).
The original classical project and dependency ZIP archives were
reconstructed byte-for-byte on Python 3.12.16 and zlib 1.4. The new
composed ZIP passed the exact LX archive checks with 50 entries and
184,452 bytes. The 51-entry dependency archive and archived WASI
runtime also matched their earlier digests. See [raw dry records](fresh-preflight.json).

The original HDBSCAN builder requires the earlier whole-classical
metered binary and six object files. The fresh recipe still uses the
pinned upstream sources, static ABI checks and binary meter, but
rebuilds only the five required sklearn helper extensions and
MurmurHash3. It builds the three original HDBSCAN native kernels and
the one verified UMAP epoch, in a **single** fresh link. It records
old helper object hashes for comparison only. It does not count an
earlier app execution or old meter output as proof of the new module.

```sh
python3 -IB build_fresh_wasi.py "$LX_BUILD" "$SKLEARN_SOURCE" "$HDBSCAN_SOURCE" "$RECIPES/cvxpy-osqp" "$WABT_ROOT" fresh-work fresh-link
node run_fresh_wasi.mjs "$LX_REPO" "$PAIR_A_DIR" fresh-link fresh-work classical/project.zip classical/dependencies.zip fresh-result wasi-job.json "$HDBSCAN_SOURCE" "$SKLEARN_SOURCE" "$UMAP_SOURCE"
```

The builder defaults to checking inputs only. `WABT_ROOT` contains
`include/wabt` and `lib/libwabt.a`; the preflight checks all 64 headers,
the library, reader C++ source and compiler. Use a fresh scratch and
receipt directory when granted a build. The loader defaults to archive
verification, not native admission. The `LX_UMAP_LINK_SHA` and
`LX_UMAP_PROJECT_SHA` pins and explicit `--admit` apply only to the fresh
metered output. Keep its admission receipt for any later single run.

No native build, guest or production deployment was performed by this
preflight. The size, linear memory and fuel of the composed run are
not known yet.
