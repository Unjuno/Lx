# Exact plain-text Rich sensor report

The official archived Rich 15.0.0 APIs rendered two synthetic sensor rows
in one offline metered LX WASI call. Signed means, unsigned spans, Unicode
labels and row order, every space and border, and absence of ANSI escape
sequences matched an independent literal oracle. The four changed-output
controls are verifier tests, not four additional guest calls. A native
CPython 3.15 control from the same projected package bytes gave identical
stdout. Metadata reports Pygments 2.21.0, markdown-it-py 4.3.0 and mdurl 0.1.2;
that alone is not evidence of their individual API operations.

Run `python3 -IB verify_receipt.py` to check the saved result with no new
guest. The text includes the projection recipe, its exact input/member
pins, the fixture and runner; it does not embed donor code or binaries.
`stage.py BASE_ZIP DONOR_ZIP NEW_PROJECTED_ZIP` requires the original
pinned archived inputs. The guest runner defaults to verification; do
not replay these records. This receipt is not a hosted Sites test.
