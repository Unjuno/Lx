# OSQP host capture correction

The first engine process stopped with SIGXFSZ, no output and no observable guest instantiation; see the immutable guest-01 records. The process-wide 2,000 B file ceiling is a plausible cause, not a proven Wasmtime diagnosis. It has been replaced by independent parent-side pipe bounds of 2,000 B, without modifying the engine, module, capability settings or numerical certificate. Excess output and timeouts kill and reap the engine process. The original launcher and failure evidence are retained.

Host mock test (no WASI): `python3 -B test_pipes.py`. Six cases passed: healthy output, exact boundary, separate stdout/stderr overflow, live timeout, and timeout after closing both pipes. No second OSQP guest has been launched.
