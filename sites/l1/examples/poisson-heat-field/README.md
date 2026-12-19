# Bounded cell-by-cell heat solve on LX

Supply a table of 64 cell heat loads and an affine boundary temperature.
The application solves the unit-square Poisson problem with genuine
scikit-fem **11.0.0**, P1 elements, and the existing SciPy sparse solver.
It saves the resulting 9×9 grid as the named artifact `heat-field`.

The fixed eight-cell-per-side grid uses the same upper-left to lower-right
triangle diagonal as the [original local Poisson runner](../../../../docs/lx-offline/legacy-poisson-three-level/).
This is a new variable-load application, not another run or a claim of
three-level convergence for that older fixed sine-source test. No code string,
arbitrary path or external service is accepted.

## Input

See the [left](fixtures/heat-left.json) and [right](fixtures/heat-right.json)
examples. Keys are `schema: "lx.poisson-heat/v1"`, an `8×8` `heat` table,
and `boundary: [c,a,b]` for the boundary value `c + a*x + b*y`.
Input and output grids are row-major from bottom to top (`y` first;
`x` increases within each row). Input is at most 4,096 UTF-8 bytes.
Number magnitudes must be finite and at most 10,000; booleans are not numbers.
The output binds the exact input bytes by SHA-256 and returns 81 nodal values.

## Existing owner-only Project route

Run the following from the repository root. All provided commands **prepare
or verify files only**; they never call a live Site.

1. Reconstruct `directory.lxd` with the reviewed
   [original dependency builder](../../../../docs/lx-offline/legacy-poisson-three-level/prepare.py):
   `python3 -IB docs/lx-offline/legacy-poisson-three-level/prepare.py SCIKIT_FEM_WHEEL --write NEW_DEP_DIR`.
   Input is the pinned 165,109-byte [scikit-fem 11.0.0 wheel](https://pypi.org/project/scikit-fem/11.0.0/#files). The known
   622,740-byte directory preserves its upstream license.
2. Print the staged P0 transfer plan:
   `python3 -IB sites/l1/examples/poisson-heat-field/prepare_p0.py plan NEW_DEP_DIR/directory.lxd --request-id NEW_TRANSFER_ID`.
   A verified, authorized owner connection must send the `start` request
   once before any fragments. Save its original response. Run `next` (the
   same command with the mode replaced) with `--accepted-start START.json`. The first
   suggestion from a saved start alone is always a **read-only status** call.
   Supply `--observed LATEST.json` only for the actual most recent tool
   response or fresh read-only status. A ready response formats a single
   append or finish. Do not replay lost requests. For uncertain append or
   finish, use `--pending-append-offset BYTES` or `--pending-finish`;
   read status, and give the planner the resulting fresh observation.
   If the original start or matching progress is not established, stop.
   The planner offers the directory ID only after verified completion.
3. Prepare the project separately:
   `python3 -IB sites/l1/examples/poisson-heat-field/prepare_heat.py INPUT.json NEW_DEP_DIR/directory.lxd NEW_JOB_DIR --request-id NEW_JOB_ID`.
   Confirm the verified directory ID and the two hash-pinned upload replies
   against the manifest, then send `03-project-run.json` **once** to
   existing `runner_project_run` after the target/runtime and run are approved.
4. Keep the original IDs and acknowledgement fingerprint. Use the existing
   [checked reader](../mesh-vtu-app/read_named_vtu.mjs):
   `readNamedVtu(adapter, {jobId, expectedFingerprint, projectId, outputName: "heat-field"})`.
   The automatic reader requires the original expected fingerprint.
   If the acknowledgement and that fingerprint are missing, look up only
   the original receipt. A dataset hash is not an execution fingerprint, and
   missing evidence is never permission to send a second job. Validate the returned bytes with
   `python3 -IB sites/l1/examples/poisson-heat-field/verify_poisson_heat.py NEW_JOB_DIR/input-heat.json < heat-field.json`.

This version uses the contiguous [1 MiB P0 contract](https://github.com/Unjuno/Lx/blob/a2050b51c79523fb8b2250cbeec8a15c4be46b7a/recovery/v63/transfer.patch#L75-L86)
only for the pinned directory, not indexed/raw uploads or a generic
larger-package route. It
does not change authentication, access, limits, the existing runtime, or
actual storage policy.

## Local acceptance

[Evidence](functional-evidence.json) records two synthetic inputs with
identical total heat but different positions. The existing transfer source
handler accepted the pinned directory over a memory-backed store before
either calculation: one start, ten new fragments, one finish and two status
reads. The simulated transport discarded one append reply; read-only status
verified the offset, with no replay. Both calculations ran on real local
metered WASI; an independent exact rational check of the discrete P1 system
verified all 81 values from each result. The same job and attempt yielded
matching bytes on a second read after a **simulated** 24-hour advance.

The serving archive, hosted transfer, authorized live execution and actual
storage have not been verified by these local tests.
