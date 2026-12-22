# Named local readback for legacy science workloads

This bundle preserves four previously known Linux workloads and their local WASI named results. It does not add new legacy ledger cases, deploy LX, or certify hosted storage.

| Workload | New local evidence | What was checked independently |
| --- | --- | --- |
| [NumPy / SciPy / pandas](../legacy-numpy-scipy-pandas/) | One normal WASI run on the restored full archive and two separate reads of [the same 357-byte result](legacy178/result.json). | Original dense solve: `[2, 3]` within `1e-12` absolute error; residual within the same tolerance. Group sums `{a:3,b:4}` exactly. |
| [Optuna GridSampler](../legacy-optuna-grid/) | One normal WASI run and two separate reads of [the same 226-byte result](optuna/grid-metrics.json). | Four in-memory trials in order `0, 1, 3, 2` with losses `4, 1, 1, 0`; all complete, unique best `x=2`. No database backend was tested. |
| [Portable FEM / VTU](../skfem-poisson-vtu/) | One normal guest execution. Two separate later reads of each original [metrics](portable-fem/metrics.json) and [VTU](portable-fem/mesh.vtu) object. **The producer audit failed; there was no producer certificate.** | All 81 field values and 128 triangles, 32 zero boundary nodes, and L2 error `0.042267342667656846`. The recovered bytes are not evidence of a passing producer workflow. |
| [Dask synchronous sum](https://github.com/Unjuno/Lx/pull/201) | One normal WASI run and two separate reads of [the same 127-byte result](dask/dask-metrics.json). | Exactly 100,000 integers in 13 chunks, sum `4,999,950,000`. The original source selects the synchronous scheduler; the result bytes contain no scheduler field. |

[Evidence and exact pins](evidence.json) records the old input, built packages and observed bytes separately. The archive path was selected using a local test clock; objects and output bytes were physically read from disk. This does **not** establish elapsed-time retention, production authorization, formal Site execution or an R2 result. Preserve the supplied files byte for byte: Portable FEM metrics has no final newline.

## Reproduce with already available, authorized inputs

For the three compact-runtime cases, use the fixed v71 source, the exact wheel inputs named and verified in the corresponding `prepare.py`, Node 24 and a Python/zlib combination that reproduces the locked ZIP bytes. The [shared runtime preparation](../named-poisson-readback/prepare.py) verifies the source-side WASM, compact Python ZIP and exact shim, and stages the scikit-fem directory used by Portable FEM. The [same local disk adapter](../named-poisson-readback/local_named_disk.mjs) is reused; no third-party wheel, WASM binary or private source bundle is redistributed here. If any exact input is unavailable, stop rather than using a different wheel, runtime or unapproved source.

Set `SOURCE` to the canonical absolute directory of the separately and legitimately held v71 source. Set `RUNTIME_STAGE` to a canonical, not-yet-existing path inside a private, owner-writable local directory. Set `SCIKIT_FEM_WHEEL` and `WASI_SHIM_TGZ` to the matching, already available wheel and shim. From this directory, create the common stage if needed:

```sh
umask 077
python3 -IB ../named-poisson-readback/prepare.py "$SOURCE" "$SCIKIT_FEM_WHEEL" "$WASI_SHIM_TGZ" --stage "$RUNTIME_STAGE"
```

That step does not launch the Poisson workload. To reproduce only one desired case, set `CASE` to `optuna`, `portable-fem` or `dask`, and pick fresh absolute `STAGE` and `RUN` paths below the private owner-writable directory. Wheel directory variables contain only the required wheels; Dask also needs the separately held Packaging wheel.

```sh
case "$CASE" in
  optuna)
    python3 -IB optuna/prepare.py "$OPTUNA_WHEEL_DIR" --stage "$STAGE" || exit
    DIR="$STAGE/optuna-directory.lxd" ;;
  portable-fem)
    python3 -IB portable-fem/prepare.py "$RUNTIME_STAGE" "$MESHIO_WHEEL" --stage "$STAGE" || exit
    DIR="$RUNTIME_STAGE/directory.lxd" ;;
  dask)
    python3 -IB dask/prepare.py "$DASK_WHEEL_DIR" "$PACKAGING_WHEEL" --stage "$STAGE" || exit
    DIR="$STAGE/dask-directory.lxd" ;;
  *) exit 2 ;;
esac
timeout -k 2s 35s node --wasm-max-mem-pages=1536 "$CASE/run_once.mjs" "$SOURCE" "$RUNTIME_STAGE" "$STAGE" "$RUN"
```

Proceed only after a normal completion and creation of the fresh `proof.json` with its original admission. Take `JOB` and `ATTEMPT` from that proof, and `ADMISSION_SHA` and `PROOF_SHA` from the same producer output. Do not reuse an earlier path or synthesize a certificate. A failure stops this procedure; it is not a signal to rerun.

```sh
node "$CASE/read_twice.mjs" --parent "$SOURCE" "$RUN" "$DIR" "$JOB" "$ATTEMPT" "$ADMISSION_SHA" "$PROOF_SHA"
```

The reader does not start a guest or write objects. It checks the admitted same-attempt named bytes through the archived-result path in two separate processes. Compare full lengths and SHA-256 digests against `evidence.json`. The public wrappers are a static reprojection around the observed local workflows, not new test runs. The Portable FEM future wrapper checks the stock configuration-index read including its `.json` suffix; that correction has not been run here and does not retroactively pass the failed audit.

### NumPy / SciPy / pandas (#178), full ZIP only

Do not use the compact archive for this workload. `legacy178/workload.py` preserves the 2,939-byte original [fixed public workload](https://github.com/Unjuno/Lx/blob/30cf6fb154bb734a7587e5e155e3683c0fd720cc/docs/lx-offline/legacy-numpy-scipy-pandas/workload.py) and appends the named sink; `legacy178/example.json` is the unchanged 124-byte input. The guest uses SciPy 1.18.1, NumPy 2.5.4 and pandas 3.1.0.

If the exact full ZIP is already available, use it as `FULL_ZIP`. If not, `restore_zip.py` is the local-only recovery path from the [fixed public recovery tree](https://github.com/Unjuno/Lx/tree/204dcafb39a413ae13aa0d2b6cf49f784a50b462/recovery). It requires the 14 exact manifest blobs and 68 exact part files under the same relative paths in `RECOVERY_INPUTS`, plus the exact v39 base gzip from `SOURCE/fixtures/site-wasi/research-integrated.zip.gz`. It does not fetch, install or deploy anything. `inventory-only` resolves the exact input list from already present manifest blobs. `restore-once` verifies the full chain, the final archive and its canonical pandas bytecode, then creates one new ZIP in the private directory `FULL_DIR`. It requires local `/usr/bin/zstd` and `/usr/bin/prlimit`.

```sh
python3 -IB legacy178/restore_zip.py inventory-only "$RECOVERY_INPUTS"
python3 -IB legacy178/restore_zip.py restore-once "$RECOVERY_INPUTS" \
  --base-gzip "$SOURCE/fixtures/site-wasi/research-integrated.zip.gz" --writable-output "$FULL_DIR"
```

Use a verified `FULL_ZIP` at `$FULL_DIR/python315.zip` with SHA-256 `7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3`. Pick fresh `STAGE` and `RUN` as above. Take `STAGE_SHA` from the preflight output. Only after a normal writer completion, use its own fresh proof/IDs and hashes in the reader.

```sh
python3 -IB legacy178/prepare.py "$SOURCE" "$FULL_ZIP" "$WASI_SHIM_TGZ" --stage "$STAGE"
# Set STAGE_SHA to the preflight_sha256 printed above before launching the writer.
timeout -k 2s 35s node --wasm-max-mem-pages=1536 legacy178/run_once.mjs \
  --run-local-178-once "$SOURCE" "$STAGE" "$FULL_ZIP" "$RUN" "$STAGE_SHA"
# Set JOB, ATTEMPT, ADMISSION_SHA and PROOF_SHA from this successful local run.
node legacy178/read_twice.mjs --parent "$SOURCE" "$RUN" "$STAGE" \
  "$JOB" "$ATTEMPT" "$ADMISSION_SHA" "$PROOF_SHA" "$STAGE_SHA"
```
