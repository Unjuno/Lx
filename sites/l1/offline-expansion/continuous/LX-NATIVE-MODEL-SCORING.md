# Archived LX: native C++ scoring

Two narrow, reproducible, offline reference runs. Both use genuine upstream C++ model loading and prediction. Neither exposes a general input API, trains a model, loads a Python package, or represents a Sites deployment. The fixtures are reviewed synthetic data with exact digest allowlisting; do not pass arbitrary model bytes to the native parsers.

| Route | Model/workspace name | Result | Observed run |
|---|---|---|---|
| LightGBM 4.6.0 | heldout.txt, 4,603 B, upstream model text | stdout: 2 decimal leaf IDs and 1 binary64 score per line, exactly 9 lines | 9 scores + 18 leaf IDs exact; 12.323 ms; 16,708 fuel charges |
| XGBoost 3.0.2 | heldout.json, original numeric model and 5 rows (null means missing) | stdout: 1 binary32 score per line, exactly 5 lines | 5 scores exact including null; 41.714 ms; 53,450 fuel charges |

## Reproduce without running a guest

Use the companion [LightGBM](native-lightgbm-runtime/) and [XGBoost](native-xgboost-runtime/) evidence folders. Verify the fixture, oracle, runner, raw WASM, metered WASM and upstream source against their pins.json and observed attempt. Do not copy the legacy Linux wheel into LX. Use the pinned WASI SDK 34 (archive SHA b761e3a0721dbae9c09a0059e5fdb2bf917d1b4a8a7b430fb3b5aafb0984b2c4), same EH archive, and single-threaded wasm32-wasip1 link with section GC and 16 MiB maximum memory. The LightGBM driver uses the original tree.cpp and header. The XGBoost companion gives the generator, exact source hashes and genuine provider identities for recreating the projected utilities. No substitute model-loading or scoring code is required. Recreate new output directories, never write over a terminal. A byte mismatch is not permission to substitute a build silently.

Use the already reviewed compact meter for LightGBM, and already reviewed streaming meter for XGBoost, with the same guards. Audit that entry and loop charges are the only original-body changes, no automatic start exists, import signatures and 2-to-256-page memory are unchanged, and the mutable fuel counter is exported. Use exactly the historical Node/LX runner and profile; review original file policy, including the unchanged fd_fdstat_set_flags denial. No policy bypass or host filesystem mount.

Each companion run.mjs has this invocation (preflight compiles and checks admission; it does not instantiate or execute):

```sh
timeout --kill-after=1s 8s node run.mjs preflight "$ARCHIVE" "$RAW_WASM" "$METERED_WASM" "$PROFILE_JSON" oracle.json "$METERED_SHA256"
```

## Scoped execution contract (documented; do not launch without authorization)

On a separately scheduled run, change preflight to run and append a fresh output directory. The runner checks the fixture digest, verifies it is at most 8,192 bytes, and supplies only that named UTF-8 workspace file. The original loader exposes it read-only at /work and sets 2,000,000 fuel charges before starting. Node is v24.24.0 with SHA 564f3d4289b0ce68b048c6ec3555e7b37154ff4419409c7f1319ab211609d9cd; archived profile JSON SHA 7dd629a1892c3f2a811d850456a1aafea8dcf0b1987aabd9d76e994c079a208a. Keep the 8-second external timeout and 1-second termination grace.

Treat a pin mismatch, inability to open/read the fixture, driver nonzero exit (2 = open failure; 3 = invalid/incomplete read), loader refusal, trap, exhaustion, any stderr, wrong row count, prediction/leaf mismatch, or malformed output as NO RESULT. Do not consume partial stdout. Persist the attempt and terminal, verify stdout and attempt digests, and compare parsed numeric bits and integer leaves with the independent oracle. A missing terminal is UNKNOWN; hold without replay. No fallback outside LX or widening permissions. P13 remains unresolved and untouched; never replay it.
