# Time and depth: inspect each library separately

**One local WASI run completed.** Six APIs matched their independent
references; tzdata supplied the checked resource and threadpoolctl only
imported. No Sites request or deployment.

| Field | Observed |
| --- | --- |
| Terminal | [Exit 0, observed stop, empty stderr](terminal.json) |
| Guest Python | CPython 3.15.2, archived v56 |
| Component output | 16 lines, 1,024 bytes, SHA-256 `a1389b29cb80e02d3f8c2ab15cbe3b1201d2fae486b0c0ce8807d7403f7e83dd` |
| Fuel | 253,903,537 of 650,000,000 guest ticks |
| Elapsed inside call | 1,958.825 ms, excluding Wasm compilation |
| Linear memory / stdout / stderr caps | 96 MiB / 4,000 bytes / 2,000 bytes |

The limits above are caps, not observed memory use or hosted limits.
The paired [start journal](started.json) and terminal bind the same
runner, fixture, archive and verifier. The old attempt is not a
performance baseline: it stopped without component results, while this
run deliberately changed what it did and reported each result.

This bounded v56 WASI diagnostic isolates eight time/depth support calls.
It prints and flushes one start marker and one result per library. The
[first, distinct batch](../time-depth-boundary/) exhausted its budget
before writing anything; that batch was not replayed.

The named-zone lookup did 597 file-existence checks in the native host
control. Here pytz constructs the same named time zone directly from one
SHA-256-pinned New York TZif entry. The independent zoneinfo check reads a
different TZif entry from tzdata and checks the repeated-hour fold.
This avoids the host-observed enumeration; it does not establish how the
first WASI batch spent its fuel. Both TZif byte streams and their
transition at 06:00 UTC were checked separately.

Each component has fixed input. A failure or missing result in one lane
does not change the expected value in the others. The scopes are:

| Component (guest version) | Exact reference |
| --- | --- |
| kiwisolver 1.5.1 | Chart layout solution (40, 80, 180) |
| fontTools 4.67.0 | Five points transformed by (40x + 12, 170 − 80y) and inverted |
| contourpy 1.4.0 | Five exact intersections of 4x + 8y = 11 with the mesh |
| python-dateutil 2.9.0.post0 | Elapsed seconds 0, 3,600, 7,200, 10,800 across explicit offsets |
| pytz 2026.6 | The repeated hour has UTC offsets −04 and −05 |
| tzdata 2026.6 | Resource check only: the stdlib reads its data, folds (0, 0, 1, 0) |
| threadpoolctl 3.7.0 | Import only: no process scan or thread control |
| joblib 1.6.0 | Dump/load of one trusted 3 × 4 int32 grid in memory |

The [host control](host-only.jsonl) ran independently on CPython 3.12.16,
not WASI. All eight checked outcomes met the separate [oracle](verify.py).
The parser was also tested against all seventeen valid output prefixes
and rejected eight deliberately altered results. This is not a new hosted capability.

To verify the saved WASI outcome, run `python3 -IB verify.py` beside
`terminal.json`; no guest will be launched. For the exact historical
runtime pins use [v56 reconstruction](../plot-heatmap/), then run only
the preflight:

```sh
node run.mjs "$LOADER_DIR" "$METERED_WASM" "$ASSETS" --verify-only
```

Those binaries are not in this directory. A new guest is a separate
operation, requires a fresh journal and uses `--run "$NEW_JOURNAL"`.
A start without a terminal remains unresolved and must not be replayed.
