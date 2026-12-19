# Additional fixed scientific CI cases

## SymPy exact integral

The original Linux example is the definite integral of x² on [0, 1].
The smoke runs the unchanged #187 compute function against the exact
106-byte legacy fixture using actual SymPy 1.14.0 and its integrate API.
The resulting 147 canonical JSON bytes must match the public #187
artifact SHA-256, and the independent Fraction oracle must recover 1/3.

On the same PR job as the existing SciPy/pandas smoke, the actual public
v59 WASI guest uses the already verified media from that job. Only the
output transport is changed: the canonical result JSON goes to stdout
and then a local disk archive. Two new processes read the same local
attempt through the archive-only adapter. A missing archive is refused.
This does not exercise the named output FD, any hosted job, or Sites
retention. The existing SciPy/pandas check is a regression, not a new case.

Run a native check with SymPy 1.14.0 preinstalled:

    node docs/lx-offline/science-ci/archived_sympy.mjs native NEW_DIRECTORY

For a fresh WASI check, give the same script public-v59-wasi, an absent
output directory, and the existing pinned public v59 material directory
from restore_public_v59.py. Missing or changed bytes stop the check; a
historical result does not stand in for a new run.
