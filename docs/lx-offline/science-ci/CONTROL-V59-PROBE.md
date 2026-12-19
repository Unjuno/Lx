# Original Control dependency probe on public v59

This is a test-only diagnostic. It uses the exact already-restored public
v59 media through the archive-smoke loader, with its existing media pins
and 650M fuel. It does not restore, upload, or call Sites, run a Control
case, or change the CI workflow.

    node docs/lx-offline/science-ci/control_v59_probe.mjs VERIFIED_V59_MEDIA_DIRECTORY
    python3 -SIB docs/lx-offline/science-ci/test_verify_control_scipy_probe.py -v

The one WASI invocation asks SciPy 1.18.1 for four bounded observations:

- Genuine tf2ss: the original 1/(s+1), with its independently known 1x1
  state-space matrices. Extra eager Control signal symbols are listed if
  missing, without suppressing an available conversion.
- Genuine legacy splprep/splev: two coordinates on a straight line,
  requiring observed FITPACK parcur and splev C calls.
- Genuine make_interp_spline: a cubic polynomial at three intermediate
  points, requiring an observed Dierckx evaluate_spline C call.
- Genuine expm: a two-by-two non-diagonal rotation generator, requiring
  an observed _internal_matfuncs.matrix_exponential C call. The independent
  reference uses sine and cosine, not a substitute guest implementation.

The report preserves original import versus execution failures, origin and
missing-symbol diagnostics, raw guest stdout/stderr, and fuel. An independent
standard-library verifier checks the origins, observed C calls and numerical
results. JSON with an observed blocker or numeric mismatch exits 2; invalid
receipts or failure to observe the guest exit 1. Exit 0 only certifies this
small dependency probe. It is **not** a Control step-response pass, new
legacy-science case, normal Project admission, or deployed LX evidence.

With the legacy driver, missing signal or interpolation can be triggered
during eager import. The pinned SciPy source has tf2ss using normalize,
the full signal namespace loading _ltisys / make_interp_spline, and expm
using a distinct NumPy/LAPACK native extension. If blocked, first recover
the named real export or its ABI-compatible dependency; do not replace
the old computation by the analytical oracle.
