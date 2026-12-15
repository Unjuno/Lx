# L1 fixed numerical parity check

This is an acceptance fixture, not a new executor or deployment. For canonical
WASI health, submit exactly l1_numeric.py through runner_submit_site_wasi
with a fresh test request ID and default inputs. Read the original result
using runner_result only. If the stop is unknown, never send it again with
another ID. The no-input runner_probe_site_numpy checks the legacy JSPI
runtime; legacy_stdlib_missing there is not evidence of a WASI failure.

To use the verified rebuilt L1 dist and its read-only local runtime assets,
execute its recovery/v43/smoke-v58.mjs from inside the rebuilt directory,
passing the full path to the l1_numeric.py fixture. Save stdout to a JSON file.
Then invoke compare-l1.py with the rebuilt root, the smoke JSON, and the exact
live terminal receipt JSON. Use the unmodified smoke-v58 object (serial_objects
in zip-head, zip-tail, fonts order; positive integer fuel; text result), not
a copied result string. For the live l1.execution/v1 receipt the CLI compares
source bytes and SHA to the fixture, and runtime SHA to the rebuilt Worker
stamp. It requires a stopped, successful and complete live capture and exact
expected output on both sides. Job IDs, durations and fuel may differ.
The smoke record alone does not attest its source or build; use the verified
rebuild and run the stated fixture directly.

On success outputs_sha256 is the shared digest. On failure it is null;
expected_stdout_sha256, local_stdout_sha256 and live_stdout_sha256 distinguish
the expected bytes from the supplied text (null for missing or invalid text).
An observed digest alone is not proof of a complete or successful execution.
This tests the fixed synthetic sample only; it does not certify optional Linux
profiles, concurrent execution, or durable storage.
