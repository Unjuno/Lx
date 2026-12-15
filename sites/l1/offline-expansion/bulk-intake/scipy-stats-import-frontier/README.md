# LX archived WASI: SciPy stats import frontier

The requested real `scipy.stats.t.interval` is **still blocked** in this
archived SciPy **1.18.1** / CPython **3.15.2** guest. This diagnostic
locates the first two blockers *after restoring the unchanged stats
entry point*, without stubs, changed SciPy imports, or native rebuilds.

Both measured runs used the same pinned legacy WASM
`03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652`
and ZIP `b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1`.
Only the contents of an independently pinned, read-only temporary
project ZIP changed. A trusted local test prepends nothing to global
import paths; it appends that verified ZIP's `scipy/` directory to the
already loaded SciPy package path, and checks the resolved stats origin.

| Mounted diagnostic input | Real result |
| --- | --- |
| Unchanged `stats/__init__.py`, `_warnings_errors.py`, `_stats_py.py`; original license; 119,208 B | Entry runs to `_stats_py.py:40` and raises `ModuleNotFoundError: scipy.spatial`. 467 B stdout, SHA-256 `a8aac25f1e3f7649e7997dd50f0a58754301e566e9f9eadca44a76dbff4d4f76`. |
| Same files plus original `spatial/distance.py` and the prior LX cKDTree-only spatial entry; 139,229 B | The real compiled-backed `cdist([[0,0]], [[3,4]])` returns 5. Unchanged `_stats_py.py:42` then raises `ImportError: cannot import name 'milp' from 'scipy.optimize'`. 565 B stdout, SHA-256 `61e9cc93b01d42251999fa54788fa9363844f585e5a9b7a558ee02103bc677eb`. |

The base archive has root-finding/fmin support but no public `milp`
export. Its distance binding is registered; `scipy.optimize._highspy._core`
and `scipy.stats._stats` are not registered in this executable. Those two
negative registration checks are not attempts to run either native
module. Additional blockers beyond the observed import are not proven.
In particular, packaging only the `stats` Python files does not qualify
the statistically equivalent lower-level special-function result as a
`scipy.stats` result.

## Reproduce

Use the exact saved [SciPy 1.18.1 upstream sdist](https://pypi.org/project/scipy/1.18.1/)
at `$PINNED_SCIPY_SDIST`, 30,781,235 B, SHA-256
`52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307`,
and the recovered pinned legacy runtime at `$ARCHIVED_LEGACY_RUNTIME`.
The packer reads only selected members, does not extract the tar onto
the host, and checks both deterministic output ZIP hashes.

```sh
FIXTURE_DIR="$(mktemp -d)"
python3 -I -S -B prepare_prefix.py "$PINNED_SCIPY_SDIST" "$FIXTURE_DIR" &&
node verify.mjs "$ARCHIVED_LEGACY_RUNTIME" stats-prefix "$FIXTURE_DIR/stats-prefix.zip" &&
node verify.mjs "$ARCHIVED_LEGACY_RUNTIME" stats-plus-spatial "$FIXTURE_DIR/stats-plus-spatial.zip"
```

The wrapper exits successfully when it observes the two expected
failures, not when the requested stats operation succeeds. No wheels,
installs, compiled changes, hosted dependency submissions, or live
release changes are included. These are small import-prefix probes,
not a complete SciPy stats closure or a proposed production patch.
