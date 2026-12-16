# QuTiP via the normal LX project entry

Supply one UTF-8 model, not Python scripts. Build its immutable project ZIP with
`python build_project.py model-open.json open.zip qutip-open` and submit its SHA
through `runner_dataset_put`. Send the generated request to `runner_project_run`.
The project binds the raw model SHA-256 in argv and reads the same bytes from its
read-only ZIP. Both adapters are retained from the unified profile. The ZIP is
reproducible; it is not checked into this PR.

Read the original job via `runner_result`. Only a proven queued job can be
continued, once, with the same ID. Never re-submit or continue after uncertain
stop. Save the submit/read-only responses and their trusted digest. To compare
the recorded acceptance without running anything:

```sh
python -c 'from recover_job import verify; import json; s=json.load(open("start.json")); t=json.load(open("terminal.json")); print(verify(s,t["result"],json.load(open("recovery.json"))))'
```

## Scope

The actual LX project submission, claim, and result code used an in-process
conditional-write storage seam, real WASI execution, and the pinned unified
QuTiP runtime (WASM 4e94f643…, ZIP 01599804…). This is **not** a hosted Sites
deployment, cross-restart hosted persistence proof, or full compatibility claim.
The Bell project reached queued admission without a guest. Only the dissipative
dynamics project was executed: one claim, one guest, confirmed stop, two
identical read-only recoveries. 6.589 s worker start-to-finish, 489,334,900 of
650M fuel, 96 MiB memory cap (not measured peak), 975 stdout bytes. The result
is byte-for-byte identical to the independently verified dynamics fixture.
No additional guest ran. Published JSON receipts retain exact job/attempt,
immutable input identifiers and limits. `worker-pins.json` identifies the local
worker source files; the runtime manifest itself labels this local-development.
