# Original continuous-time Control step through the public v59 Project

Run the unchanged [old Linux fixture](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L57-L62):
`control.tf([1],[1,1])`, `control.step_response`, and 101 explicitly
supplied points from 0 to 5. The original reference is \(1-e^{-t}\),
with a \(10^{-10}\) tolerance at every point. The old python-control
0.10.2 implementation is retained. NumPy and SciPy are the versions in
the public v59 bundle, not the original native Linux versions.

The fixed 141,767 B Project follows the earlier official nonplotting
profile. Its only additional changes relocate unused imports to
their original use sites, with a per-source non-import AST identity
check. The textbook continuous unit-step uses SciPy `tf2ss` followed
by `expm` of the augmented 3×3 matrix, not FITPACK/Dierckx,
continuous-time output interpolation, or the discrete-time simulator.
The guest requires those two real calls, the C builtin inside the
matrix exponential, and rejects an unexpected
interpolation import. The pinned 243,459 B #199 sidecar supplies only
the original SciPy `tf2ss` implementation to this guest; existing
v59 signal windows are untouched. There are two ordinary ZIP mounts,
not a new loader, changed caps, stub module, or native replacement.

One local WASI guest must complete before two processes retrieve the
same job/attempt from a newly written local disk record. The existing
independent Decimal ODE oracle checks the entire response after the
second read. An absent archive must refuse retry. This is evidence
for the original fixed continuous calculation, not arbitrary
Control, FITPACK, device control, named FDs, or a hosted Site.

## Ordinary CI, after the existing pinned v59 and SciPy-sidecar preparation

```sh
step=docs/lx-offline/science-ci/control-old-step
control_ref=abeb0e46a3d56c98b4534f73202a5a7ef5a0af87
git init --quiet "$scratch/control-source"
timeout 45s git -C "$scratch/control-source" fetch --no-tags --depth 1 https://github.com/python-control/python-control.git "$control_ref"
test "$(git -C "$scratch/control-source" rev-parse FETCH_HEAD)" = "$control_ref"
git -C "$scratch/control-source" -c advice.detachedHead=false checkout --quiet FETCH_HEAD -- LICENSE control
python3 -SIB "$step/test_prepare_control_ci.py" -v
python3 -SIB "$step/prepare_control_ci.py" "$scratch/control-source" "$scratch/control-project.zip"
timeout 30s node "$step/archived_control_ci.mjs" run "$scratch/control-project.zip" "$scratch/scipy-tf2ss.zip" "$scratch/v59" "$scratch/control-step-result"
```

Use the already built sidecar from the same job, not a second
restoration or downloaded numerical binary. A failed pin, unavailable
function, wrong call path, truncated output, or oracle failure stops
without substituting an earlier result.
