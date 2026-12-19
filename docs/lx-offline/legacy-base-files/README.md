# Old Linux base file behavior in the public offline WASI CI

The old [base fixture, lines 26–28](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L26-L28) contains three non-science checks.

- **Selected input (line 26, file behavior only):** an ordinary dataset run sees the selected two bytes `42`, an ordinary write to that synthetic mount is denied, and both the guest-visible bytes and original stored dataset remain unchanged.
- **Separate runs (line 27, file behavior only):** a subsequent ordinary workspace run can read its own selected snapshot but not the previous run's dataset. These are consecutive jobs using one runner; both must return their own stopped successful terminal. This does not claim writable Linux scratch or equivalent OS, path, GPU, or network isolation.
- **Expected failure (line 28):** the [existing receipt](../legacy-expected-failure/README.md) already shows the genuine local `ValueError`, stopped failure, and a later read from simulated retention. Recheck that saved evidence without a third guest; do not recast it as a successful calculation.

After the existing public v59 restore in the archive CI, reuse its **same** directory:

```sh
node docs/lx-offline/legacy-base-files/run_wasi.mjs "$scratch/v59"
python3 -IB docs/lx-offline/legacy-expected-failure/verify_saved.py
```

For fast independent dispatcher/gate regression without a guest:

```sh
node --test docs/lx-offline/legacy-base-files/suite.test.mjs
```

Only `run_wasi.mjs` uses the restored, digest-checked public WASI; it reports two genuine instances only after both pass. It exercises the checked-out source handler and an in-memory object-store adapter, not an authenticated MCP endpoint, physical R2, hosted retention, deployed LX version, or current Sites. Unit tests are source-handler/observability checks with a synthetic executor; they are not proof of guest file behavior. This does not increase the count of scientific workflows.
