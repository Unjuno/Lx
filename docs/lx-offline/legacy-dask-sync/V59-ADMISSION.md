# Dask: why the existing r2 profile cannot run through the public v59 Project

This is an admission audit, **not a new run, a missing-implementation claim, or a hosted result**. The [fixed Linux case](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L114-L118) uses genuine Dask 2025.5.1: `dask.array.arange(100000, chunks=8192, dtype=np.int64)` and `sum().compute(scheduler="synchronous")`. Its checked result is 100,000 records, 13 partitions, sum 4,999,950,000. The [previous local guest](dask-r2-a.terminal.json) actually executed once on the later runner source plus compact WASI donor. Its same-attempt read after simulated expiry is evidence about the mock bucket, not current Sites. The old Linux lock used NumPy **2.2.6**; the prior local guest and public v59 use **2.5.4**. Neither latter venue is exact dependency-version parity with old Linux.

The reconstructed [r2 payload manifest](package-manifest.json) calls for a 1,953,254-byte read-only directory (145 entries) and two dependency ZIPs (256,838 B / 84; 256,168 B / 45), plus the one-file project. The tracked recipe and wheel pins are available; these are not deployable material merely because the manifest exists.

1. The pinned [public Project bundler](https://github.com/Unjuno/Lx/blob/69820b5a5ed12fe3c8bbfc4d650032682ac7bbca/project-bundle.mjs#L3-L38) validates at most 128 entries per ZIP and at most 256 KiB of stored bytes per bundle. The [runner/loader pairing](https://github.com/Unjuno/Lx/blob/69820b5a5ed12fe3c8bbfc4d650032682ac7bbca/recovery/v43/source/fixtures/site-wasi/site-wasi-runtime.mjs#L54-L61) accepts a project and **one** dependency ZIP, with no directory dependency. Even redistribution of all 275 recorded files across the two supported ZIPs is 19 entries over the aggregate bound before content/type checks.
2. Upstream [Dask v2025.5.1 config initialization](https://github.com/dask/dask/blob/2025.5.1/dask/config.py#L837-L847) opens `dask.yaml` as a real sibling file on import. This is not an optional test fixture. The public ZIP validator disallows YAML; normal Python file access also cannot transparently open a path inside a ZIP. Merely renaming the resource or replacing the loader would not preserve the existing admitted case.

Run the audit without a guest, network access, or writes:

```sh
python3 -IB docs/lx-offline/legacy-dask-sync/check_v59_admission.py
```

The audit recomputes the integer answer and validates the **existing** receipt identities and bytes. Expect `"admitted": false`; `--require-admitted` returns status 2 for that refusal. It deliberately rejects changes to the pinned policy files so changed runtime conditions get a new review. If the exact public wheel payloads have already been reconstructed with the published recipe, pass `--prepared PATH` to also validate their sizes, entry counts, and digests.

A fresh run needs a separately supported ordinary lane that can mount this complete, fixed dependency profile with file resources as read-only files, or verified evidence that the exact closure is already bundled. Exact old version parity additionally requires the old NumPy version on the target ABI. Do not bypass current mount limits, trim an unproved closure, use a substitute version, or count replay of the published stdout as a new run. Once the normal lane exists, run the fixed case once, keep its original job and attempt, re-read its output twice from local saved storage in distinct calls, and verify the output SHA and integer oracle.
