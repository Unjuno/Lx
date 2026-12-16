# QuTiP 5.2.0: three-object WASI reconstruction

**Scope:** check the original `qutip.core.data.{base,convert,dispatch}` together
before considering a link. This is an offline recipe, not a working QuTiP
package. There is no linker, guest, import, Qobj test, or Sites mutation here.
Build-host tools are not dependencies of a deployed LX runtime.

## Read-only preflight (default)

Use Python 3.10+ on a POSIX build host. Supply a checkout or file tree from
[qutip/qutip at d1ce80d4](https://github.com/qutip/qutip/tree/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077)
and the LX build directory containing the exact toolchain named in
[inputs.json](inputs.json). Running the following commands does not start a build.

```sh
cd docs/lx-offline/qutip-compact
python3 -B test_reconstruct.py -v
python3 -B reconstruct.py "$LX_BUILD" "$QUTIP_SOURCE"
```

The 16 pinned files are license, three Cython sources, their declarations
and the integer type header. Each is identified by byte length, Git blob
and SHA-256. Only those files are staged. The 14 toolchain pins cover the
host Python binary/library, Cython launcher and package, WASI SDK compiler,
symbol reader, LLVM/Clang libraries, WASI and CPython headers, target config,
NumPy declarations and headers. See `tree_digest` for exact traversal.
Pins are a compatibility check, not attestation of a host OS or Python stdlib.
No upstream source or binary is redistributed.

## One new session, never an automatic replay

Historical **separate** object receipts:
[base](https://github.com/Unjuno/Lx/blob/4dc75da89dade6f1db636a8d52b55b6fcc14a08a/sites/l1/offline-expansion/continuous/qutip-dense-base-build/base-compile-journal-1/terminal.json),
[convert](https://github.com/Unjuno/Lx/blob/4dc75da89dade6f1db636a8d52b55b6fcc14a08a/sites/l1/offline-expansion/continuous/qutip-dispatch-recovery/convert-journal-2-observed.json),
[dispatch](https://github.com/Unjuno/Lx/blob/4dc75da89dade6f1db636a8d52b55b6fcc14a08a/sites/l1/offline-expansion/continuous/qutip-dispatch-recovery/dispatch-journal-2-observed.json).
These do **not** clear a newer or unknown attempt. A distinct fresh execution
requires an independent reconciliation of the durable job history and live
workers. If any start lacks a confirmed stop, any attempt is active, or the
ledger was lost, do not execute. Never substitute a new directory to retry.

Only after that check, a maintainer may attest a single-use durable ledger
with a `clearance.json` containing exactly:

- `status`: `cleared_for_new_compact_session`
- `manifest_sha256`: the digest from preflight
- `terminal_objects`: the object hash map under `receipts` in the manifest
- `active` and `unresolved`: both empty arrays

This is a human reconciliation gate, not an automated query of remote jobs.
A cleared run appends `--execute-fresh "$DURABLE_LEDGER"` to the preflight
command. It exclusively reserves `compact-session/` and syncs a start record
before invoking tools. A partial directory blocks every subsequent attempt.
Limits: 128 MiB free beforehand, 8 MiB per tool output file, 45 seconds per
Cython and compiler step and 5 seconds per symbol scan. Keep the directory
private. Local paths can occur in depfiles and build diagnostics.

## Reading the result

- `inputs_verified_only` means no compiler ran.
- A fresh session records actual object identities, not a promise that
  path-dependent historical bytes will match. It checks dependency paths,
  relocatable WASM sections and each module's single strong text initializer.
- The pre-link check scans **all** direct external strong definitions. In
  particular, upstream `src/intdtype.h` defines `int _idxint_size=32;`.
  A repeated strong definition is a blocking result, not something to mask
  with linker flags. `strong_collision` exits 1 and lists all owners.
- `objects_scanned` means only that these direct objects passed the checks.
  It does not prove providers, runtime imports (including SciPy sparse),
  or guest execution. An absent terminal or `interrupted_or_failed` requires
  manual reconciliation. The fixture tests use synthetic symbols and a mock
  session; they are not observations of a QuTiP collision.
