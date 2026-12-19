# Exact integrals of rational polynomials on LX

Supply a polynomial and interval as bounded numeric JSON. The project uses
SymPy **1.14.0** and the original Linux operation
`integrate(P, (x, lower, upper))`, not a numerical quadrature or a lookup.
The [original fixed fixture](../../../../docs/lx-offline/legacy-sympy-interval/)
computed only `x²` on `[0,1]`, returned a fixed stdout shape and did not
read an input dataset or produce a named result. This application accepts
different coefficients and bounds and returns the exact reduced rational
for the input actually supplied.

There is no new native extension, external Linux service, new Site tool,
or change to the existing authentication/retention path. The target
WASI Python bundle must already provide the pinned SymPy version.

## Input and existing Project route

Use [the original](fixtures/legacy.json) or
[a different polynomial and interval](fixtures/changed.json) as a template:

```json
{"schema":"lx.sympy.rational-integral/v1","coefficients":[[0,1],[0,1],[1,1]],"lower":[0,1],"upper":[1,1]}
```

Each pair is an integer numerator and a positive integer denominator; the
absolute value of either component is at most 1,000,000. Coefficients are in
ascending degree order with one to nine terms. Endpoints may be reversed
or equal. Input must be UTF-8 JSON of at most 4,096 bytes. No expression
strings, evaluation, or arbitrary I/O are accepted. The size and degree
limits are admission bounds, not measurements at every bound.

1. Run this from the repository root. It writes to a **new local directory**;
   it does not send anything:
   `python3 -IB sites/l1/examples/sympy-rational-integral/prepare_integral.py INPUT.json NEW_DIR --request-id ORIGINAL_ID`.
2. After verifying the target owner-only LX runtime and confirming the one
   authorized run, pass the generated 01 and 02 request bodies to the existing
   `runner_dataset_put`. Check the returned project and input hashes against
   `manifest.json`. Send 03 to `runner_project_run` **once**. The data mount
   and output use the existing named channel, with `retain_result:true`.
3. Keep the original job and request IDs and its acknowledged execution
   fingerprint. Use the existing [checked artifact reader](../mesh-vtu-app/read_named_vtu.mjs):
   `readNamedVtu(adapter, {jobId, expectedFingerprint, projectId, outputName: "integral-result"})`.
   The adapter is your existing authorized MCP connection; the reader
   does not submit jobs or create credentials. Save the returned bytes
   as `integral-result.json`.
4. Independently compare the result with the exact submitted input bytes:
   `python3 -IB sites/l1/examples/sympy-rational-integral/verify_integral.py NEW_DIR/input-integral.json < integral-result.json`.
   Read arbitrary-size result components with an integer-preserving parser.

The output contains the reduced numerator and denominator, plus the SHA-256
of the exact mounted input bytes, including whitespace. Live retention is
subject to the Site policy. If the acknowledgement is missing, look up the
original request; **do not resubmit**. The automatic reader requires the
original expected fingerprint; a locally prepared input hash alone is not an
execution fingerprint, and this app does not claim to derive a fingerprint
from an unverified serving runtime.

## Verification scope

The linked observations are **real local metered WASI**, using the existing
owner Project source handler and a compatible older scientific ZIP, with a
**simulated** object store and clock. The fixed original returns `1/3`; the
different polynomial returns `-1/9`. Independent rational arithmetic
checks the values. Each result is read again from the same job/attempt
after a simulated 24-hour advance, without a new dispatch or read-side
write. In the changed run the simulated transport discards the acknowledgement;
the matching fingerprint was calculated from the exact local source **before**
submission. This does not prove automatic recovery for an arbitrary runtime,
deployed LX execution, or real storage preservation.

- [Original input recorded locally](legacy-evidence.json)
- [Changed input, lost acknowledgement simulated locally](changed-evidence.json)
