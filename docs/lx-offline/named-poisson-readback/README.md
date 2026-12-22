# Named Poisson archive on a local disk

The [original Linux three-level workload](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L15-L34), preserved in the [existing case fixture](../legacy-poisson-three-level/), also ran once as an ordinary local WASI Project.
The arithmetic and output JSON did not change; the program wrote it to the
`poisson-metrics` named descriptor instead of stdout. The local archive was
read in two separate processes under the same job and attempt, with no new
runs or writes. Both reads returned [the same complete 660-byte result](poisson-metrics.json),
SHA-256 `44160a5363f9c13e716a9f821a220abb5061dc98218472eee227519fc9991e89`.
The bytes also match the earlier stdout payload; this is new readback evidence
for the same legacy case, not another case counted as migrated.

The original 81, 289, and 1,089 degrees of freedom were preserved. An independent
calculation checked nine nodal values and all three error levels. The maximum
absolute L2 discrepancy from the original Linux reference was `2.27e-16`; the
maximum independent nodal discrepancy was `7.51e-8`. The maximum relative
residual was `3.293e-14`. See the [public evidence record](evidence.json)
for exact input and runtime pins. This checks local physical retention only;
the archive-age test used a shifted clock and does not establish elapsed-time
retention, deployment, or hosted R2 behavior.

### Verify the existing data without a guest

```sh
sha256sum poisson-metrics.json
python3 -IB ../legacy-poisson-three-level/verify_stdout.py < poisson-metrics.json
```

### Reproduce in an isolated local workspace

The portable helper copies preserve the validated science path; their path
arguments and fixture labels have been made portable. They are not a copy of
production and do not contact a network service. The run that yielded the
published result used the same pinned inputs and handlers. Use a locally
available, separately authorized v71-compatible source tree pinned by the helper;
if it is unavailable or its bytes differ, the helper stops. This directory
does not redistribute the source tree, runtime binaries or third-party packages.
No download is performed by the preparation, launch or reader commands.

Use canonical absolute paths. Supply the official scikit-fem 11.0.0 wheel
(165,109 B, SHA-256 `cc9f2f2ab0f608f228a72f1eb53e0efb93c900991aad0ca355d9355b5034fe5f`)
and the official `@bjorn3/browser_wasi_shim` 0.4.2 tarball (31,373 B, SHA-256
`9c0281520d0e99f027ec7c1c79b4036c0f8168ed9bf98aba19db4737a1333782`).
The preparer builds an exact 2,079 B Project ZIP and, separately, a 622,740 B
`LXDIR001` read-only directory. The latter is not a Project ZIP and is not
admitted through the 256 KiB input-write route. Only the identified immutable
local directory is served as a read-only input to the stock validator.

```sh
# SOURCE, WHEEL, SHIM, STAGE and RUN are operator-supplied absolute paths.
# STAGE and RUN must not exist. Use a permitted private working directory.
python3 -IB prepare.py "$SOURCE" "$WHEEL" "$SHIM" --stage "$STAGE"
timeout -k 2s 35s node --wasm-max-mem-pages=1536 run_once.mjs "$SOURCE" "$STAGE" "$RUN"
```

The local launcher stops rather than replaying an existing run. After a normal
stop, take `JOB` and `ATTEMPT` from the newly written local proofs and use the
whole-file SHA-256 of `admission.json` and `proof.json` as the final two
arguments. The reader runs exactly one independent full named read in each
of its two children. The expected size is taken from the new seal, not assumed
from the published data.

```sh
node read_twice.mjs --parent "$SOURCE" "$RUN" "$STAGE/directory.lxd" \
  "$JOB" "$ATTEMPT" "$ADMISSION_SHA" "$PROOF_SHA"
```

Do not publish a local run directory or its receipt identifiers. The program's
read-only processes verify the private same-job lineage, while the repository
retains only the scientific result, a scope-limited summary, and the recipe.
