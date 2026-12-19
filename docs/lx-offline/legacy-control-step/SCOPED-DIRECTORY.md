# Smaller directory candidate for the original Control step

This alternative to the full source directory is scoped only to the two
original Python-call forms, control.tf and control.step_response, for the
fixed continuous-time, single-input single-output example and one changed
input used as a regression. It uses official [python-control 0.10.2 tag
sources](https://github.com/python-control/python-control/tree/abeb0e46a3d56c98b4534f73202a5a7ef5a0af87),
not a replacement numerical implementation and not a claim about the
original wheel bytes. The existing complete-wheel instructions, original
772-byte project, and measured standalone-donor evidence are unchanged.

The pure-Python preparation reads 13 pinned upstream blobs. The BSD license,
transfer-function implementation, state-space implementation, and numerical
function bodies are retained. The package initializer exposes just the
tested entry points and initializes the associated original defaults. The
plot-only import moves inside the plot method; plotting is not provided.
It does not install, fetch, submit, or retain anything. It produces a
580,766-byte LXDIR001 directory (previously 1,331,154 bytes), fitting the
1 MiB size gate. This is not proof that an upload or live loader accepted it.

    python3 -IB prepare_scoped_step.py /path/to/pinned/control/source
    CONTROL_SOURCE_DIR=/path/to/pinned/control/source \
      OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -IB test_scoped_step.py -v

The source directory must contain the unmodified release LICENSE and the
listed control Python files. Add --write ABSENT_LOCAL_DIRECTORY to prepare
an isolated local copy; the default reports a checked digest without
writing files.

On native CPython with real SciPy 1.17.0 / NumPy 2.3.5, the extracted
candidate ran with new Matplotlib imports forbidden. The genuine SciPy
tf2ss and expm were each observed twice without substituting a kernel.
All 101 points of G(s)=1/(s+1) and all 101 of G(s)=-2/(3s+6) match an
independent Decimal exponential reference, with maximum absolute errors
3.92e-16 and 4.75e-16 respectively, below the original 1e-10 tolerance.
See [recorded native test results](scoped-host-evidence.json). The saved
original and negative-gain samples have the same individual SHA-256 values
as the earlier native run.

## Offline verification in ordinary CI

    python3 -SIB docs/lx-offline/legacy-control-step/test_verify_scoped_saved.py -v

This runs with no site packages, network, Python-Control, SciPy or WASI.
It checks the retained sample bytes and digests and recomputes all 202
numbers from independent analytic expressions. It rejects changed data
even when the stored digest is updated. The producer's original source
digests are checked as file identities, not external attestations.
It verifies saved native evidence, not a new LX or native computation.

To recreate the samples after setting up the previously described pinned
native prerequisites, optionally set CONTROL_CAPTURE_DIR to the path of a
new local directory when running test_scoped_step.py. Nothing is written
there without that explicit option. The two files are synthetic fixtures,
not results recovered from LX.

This removes a size obstacle, not the native dependency gate. The scoped
code still needs a genuine compatible SciPy signal and interpolate closure
and linalg matrix exponential. The compact LX declaration's signal
windows alone do not provide that path. Recheck the candidate on one
identified LX metered native stack, with both independent result checks,
before any separately approved owner-only run or saved result claim.
No LX guest, deployment, upload, or hosted result is represented here.
