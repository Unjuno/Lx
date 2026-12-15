# Local archived WASI checks for six separate source ZIPs

Five default fixture cases in [archived-wasi.json](archived-wasi.json)
matched exact expected output, had empty stderr, and completed normally
in separate local guests. The sixth, tqdm, produced the expected
iteration but emitted a warning when its monitor tried to create a
thread; it is recorded as a failed *unmodified configuration*.

The [explicit no-monitor retry](tqdm-no-monitor.json) passed. The code is
the same official source ZIP; the fixture sets
`tqdm.tqdm.monitor_interval = 0` and uses disabled progress display.
No thread support or progress-terminal compatibility is certified.

The replay fixes the old WASM, stdlib and shim, pins each ZIP, and
checks the imported package path. Run with the archived local
runtime and unchanged candidate ZIPs from this workbench:

```sh
node verify_archived_source_batch.mjs /path/to/archived/runtime /path/to/candidates
node verify_archived_source_batch.mjs /path/to/archived/runtime /path/to/candidates tqdm-no-monitor
```

No current Sites request, wheel-equivalence claim, or hot dependency
mount qualification was performed.
