# Harwell–Boeing sparse integer interchange in LX

This bounded scientific calibration job reads a legacy fixed-column sparse operator using the genuine upstream SciPy 1.18.1 Harwell–Boeing reader, scales rows using the real SciPy CSC implementation, applies the operator to a sample vector, and writes and re-reads a fresh Harwell–Boeing matrix with upstream APIs. The pure-stdlib fixed-column oracle and unmodified stock desktop SciPy 1.17.0 both verified the same returned bytes.

## Scope

Exactly 5 × 6 integer unsymmetric assembled (IUA) matrices, up to 24 stored entries, |value| ≤ 99, ASCII LF input ≤ 2,500 bytes, exactly three fixed-width (4I4) sections, one-based monotone pointers, and strictly ascending unique row indices per column. This rejects noncanonical indices, unsupported descriptors, RHS, real/complex/symmetric variants, extra data and mismatched counts. It does not promise full format coverage. A stored zero stays stored, whereas empty columns remain empty. Input metadata title/key are preserved.

## Reproduction

The three `hbup/` files are unmodified upstream files from `scipy-1.18.1/scipy/io/_harwell_boeing/` in the pinned sdist SHA-256 `52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307`; see `project.json` for individual hashes and `scipy-license.txt` for upstream terms. A bundle-local package name isolates this copy without claiming the sparse runtime's stock `scipy.io` namespace exports it. Unchanged genuine SciPy sparse/native modules run using the existing pinned LX stack.

Run `python3 -B fixture.py` then `python3 -B host_checks.py`; those check 36 data variations, 431 values, and 13 refusals. Run `python3 -B pack.py STAGING/project.zip` and `python3 -B gate.py STAGING` for zero-instance admission using the pinned runtime from [pandas runtime recovery](../pandas-utc-observation-csv/). Guest execution uses fixed caps, slot allocation and a fresh journal, and must never repeat unresolved work.

## Evidence

One ordinary offline LX guest exited successfully in 2.889 seconds at 312,820,694 / 650,000,000 fuel, no stderr/termination; configured maximum 96 MiB. The emitted Harwell–Boeing result was 327 bytes, SHA-256 `431cc4d3047856b91d26717fa9ca7fb19a80ab966993742a9a88495476eb0c43`. It retained 8 entries including 1 stored zero, with columns 2 and 6 empty, and returned the exact row product [72, 84, 21, 180, 16]. Source, host-byte equality, and exact independent checks are recorded in `same-guest-readback.json`. The original START is unchanged; the terminal is a redacted copy that retains the original terminal and stdout digests. Recoverable stdout and output file bytes are excluded from all tracked receipts. This is offline verification, not a hosted Sites deployment.
