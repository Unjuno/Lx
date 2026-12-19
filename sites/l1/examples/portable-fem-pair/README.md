# Portable finite-element field and VTU pair on LX

Run one genuine scikit-fem 11.0.0 P1 solve and download **two artifacts from
the same attempt**: `fem-metrics` (JSON) and `fem-field` (VTU). The genuine
pinned meshio 5.3.5 implementation writes and reopens the field before
the project emits it. A visualization file contains the computed
temperature at all 81 vertices and heat flux at all 128 triangles.
The vector is `−grad(T)` for normalized conductivity 1, with a zero
out-of-plane component. The JSON contains the VTU digest, the exact
input digest, the temperature grid and maximum flux norm.

There are two input modes:

- [Legacy sine](fixtures/legacy-sine.json) preserves the original Linux
  portable-FEM operation: `−ΔT = 4π² sin(πx) sin(πy)`, zero boundary,
  fixed P1 grid, depth 3 and degree-five quadrature. The separate
  [older fixed output](../../../../docs/lx-offline/skfem-poisson-vtu/)
  encoded the result inside stdout; it did not provide the current
  same-job named pair.
- [Cell heat](fixtures/heat-left.json) accepts the same 8×8 y-major heat
  table and affine boundary `[c,a,b]` as
  [the numeric heat application](../poisson-heat-field/).
  It solves once and recovers the field and physical derivative
  together. The 81×128 mesh exceeds the bounds of the separate
  [user-mesh VTU converter](../mesh-vtu-app/); those bounds are unchanged.

Input must be UTF-8 JSON, at most 4,096 bytes. The app does not evaluate
expression strings, accept arbitrary paths or start an external service.

## Use the existing owner-only Project API

1. Reconstruct the pinned `directory.lxd` with the
   [scikit-fem dependency recipe](../../../../docs/lx-offline/legacy-poisson-three-level/prepare.py)
   and stage it with [the existing offline P0 planner](../poisson-heat-field/prepare_p0.py).
   Its verified dependency ID must be the exact 622,740-byte manifest.
   Reconstruct the pinned public meshio profile with
   [the existing meshio builder](../../../../docs/lx-offline/meshio-vtu/README.md).
   A verified completed directory transfer can be reused as is.
2. Prepare a new local request bundle:
   `python3 -IB sites/l1/examples/portable-fem-pair/prepare_portable.py MESHIO_PROFILE.zip INPUT.json NEW_DIR --request-id ORIGINAL_ID`.
   The command writes local files only; it never sends a tool call.
3. Check the verified directory ID and both immutable dataset upload
   replies against the manifest, then submit the prepared Project once
   through a verified and authorized owner-only LX connection.
4. Keep the accepted job ID, attempt, and original expected execution
   fingerprint. Use [the paired reader](read_fem_pair.mjs) to verify both
   named artifacts and their link to this job and input, then save the
   returned binary bytes as `field.vtu` and `metrics.json`. If an
   acknowledgement is missing, use only the original receipt; a dataset
   hash is not an execution fingerprint. Do not infer that retry is safe.
5. Independently verify your inputs and resulting bytes:
   `python3 -IB sites/l1/examples/portable-fem-pair/verify_fem_pair.py NEW_DIR/input-fem.json metrics.json field.vtu`.

## Local and hosted evidence are separate

[Local acceptance](functional-evidence.json) records the original sine
case and one variable heat case, each from one real metered WASI guest.
The [previous pinned dependency transfer evidence](../poisson-heat-field/functional-evidence.json)
is reused by unchanged digest; it is not counted as a new transfer. Both named outputs were
retrieved by the same attempt again after a **simulated** 24-hour advance.
The independent verifier checks the discrete temperature field, geometry,
the 128 heat-flux vectors, and both-file integrity. The named pair,
its physical metadata, and its read-only recovery are the new
capability; no change is made to the old calculator or either app above.

This is not proof of authorizing or reaching the active owner-only Site,
actual deployed binary identity, or production storage behavior.
