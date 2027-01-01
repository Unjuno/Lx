# CPython 3.15.2 and Polars 1.30 native intermediate source checkpoint

This directory preserves source identities, a small CPython command-entry derivative, and portable stock build commands for a **native material milestone**, not a complete scientific runtime or a released binary. No workflow is added.

## Material prerequisites

- Exact CPython commit `5e58eaad7c58df58dfa8ea549c87996e01dd1077` / tree `dd16465b91a6d7da5fb5ea3bc5be7558585b9b34`; see `source-lock-and-stock-target-recipe.json` for the selected source files and genuine stock host and target command forms. Source attribution: [python/cpython](https://github.com/python/cpython/tree/5e58eaad7c58df58dfa8ea549c87996e01dd1077); the identical full upstream license is already retained at [fixtures/site-wasi/CPYTHON-LICENSE](../../../../fixtures/site-wasi/CPYTHON-LICENSE).
- The earlier [Polars 1.30 static source checkpoint](../formal36-polars130-static-wasip1-source/README.md) and its [narrow adaptations](../formal36-polars130-static-wasip1-source/README-narrow-wasip1-adaptations.md) give the exact published source/lock material and patches. These are prerequisites, not replaced or duplicated here.
- Genuine matching host CPython, exact WASI SDK 34, stock Wasmtime 38.0.3 and actual target-generated CPython configuration. The recipe uses environment placeholders for the verified material paths; never fill them with fabricated target metadata or host sysconfig. All build outputs must stay in a fresh or explicitly verified owned build root, with real tool and source provenance.

## Observed stock material results

1. Stock target configure and `make -j1 pybuilddir.txt` generated the actual wasm32-WASIp1 target sysconfig and headers. Target pointer size is 4, shared/debug/free-threaded flags are 0, and the stock library is `libpython3.15.a`.
2. The stock Makefile compiled 246 unique target objects and built 7 support archives, then archived exactly 233 ordered core members (42,996,026 bytes). Actual archive-member equality, Wasm target objects, archive order and required stock symbols were checked. The target recipe gives the complete ordered object roster, the seven archive targets, and the actual separate `make -j1 libpython3.15.a` core archive command. The serial object/support and combined command forms are source-derived portable forms, not claimed exact historical argv; the observed run separated the object/support, core archive and readback roles. No target executable or guest ran in that stage.
3. The root-only stock Cargo invocation leaves the prior compiled dependency graph unchanged and changes the selected root output from staticlib to rlib. The observed 247-unit graph had all 246 nonroot rows identical; the actual root command completed successfully with 205 fresh predecessors and one new root event. The root rlib was 1,807,356 bytes; actual strong `PyInit_polars` is a real Wasm function returning i32. No full aggregate staticlib was emitted.

The exact `cp315-polars-entry.c` (401 bytes) is derived from stock `Programs/python.c`. It adds registration of `polars.polars` through `PyImport_AppendInittab` before the original `Py_BytesMain`, returning failure if registration fails. The accompanying patch applies to the exact 266-byte stock file and reverses exactly. It preserves the Windows branch. The actual stock SDK compilation returned RC0 with known release and produced a 9,023-byte relocatable object. It does not change generated CPython configuration, emulate Polars, or invent a provider. This is the documented modification for the CPython license.

## Important remaining boundary

A subsequent genuine strict link and execution must still prove the combined target module, real imported module behavior, and the exact same-guest Arrow/Polars/DuckDB scientific fixture. Capacity, full integration, existing regression parity, final link and formal completion are **not** established by the native material results above. Neither a successful compiler artifact nor a cache object is a linked guest. No unverified DuckDB or NumPy candidate is adopted by this checkpoint.
