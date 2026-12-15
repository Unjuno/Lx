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
live terminal receipt JSON. It checks source and runtime SHA, successful stop
and untruncated capture, and byte-identical expected scientific output.
Job IDs, durations and fuel may differ and are not part of output equivalence.
This tests the fixed synthetic sample only; it does not certify optional Linux
profiles, concurrent execution, or durable storage.
