# P20 canary against the archived LX loader

The exact P20 bytes pass `WebAssembly.validate`, compilation, and the
original loader's function-import admission check in Node v24.24.0.
That is format validation only. No instance or WASI guest was started.

The module exports only `memory` and `_start`. The pinned LX loader
checks for a `WebAssembly.Global` named `__l1_remaining` before calling
`wasi.start`. The precise source-derived refusal is
`unmetered_wasi_module`; the unmetered run was not attempted. The
static import and memory review for the same binary established seven
allowlisted WASI Preview 1 function imports, no non-function imports,
one linear memory from 2 to 256 pages, and no Wasm start section.

Reproduce the no-guest inspection with the pinned Node and the same
archive/profile bytes:

```sh
node preflight.mjs ARCHIVE_DIRECTORY EXACT_P20_WASM PINNED_PROFILE_JSON
```

[Readback](preflight.json) records the positive format result, the
negative loader eligibility result, and the hash of the executed
inspection source. This does not resolve the older P13 link attempt.
The archived CPython WAT metering script asserts more than 500
defined functions **and** loop headers; this probe has 129 defined
functions, so that script is not a drop-in. The next experiment
requires an independently reviewed, exact canary-specific metering
artifact. Exporting a counter without instrumenting it would not
be valid evidence.
