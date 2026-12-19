# Expected failure: legacy infrastructure behavior only

The [old Linux infrastructure fixture](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L28) raises `ValueError('fixed expected failure')`. This is an intentional failure, not a scientific calculation or a successful job.

The [saved local run](wasi-terminal.json) used genuine metered WASI and the ordinary source-level inline WASI submit handler with a simulated object store. The 650M fuel bound let the exact exception reach a stopped terminal: exit 1, complete stderr, and no stdout. The guest used 70,157,953 fuel and 0.634 seconds in this one run. A separate read-only connection after a simulated +24-hour shift returned the same failed job, attempt and output. Claim, terminal and archive were each written once. No new guest ran during recovery.

The earlier, separately scoped 64M attempt returned exit 124. That observation did **not** establish the original `ValueError`, and its full receipt is not saved here. Do not count it as reproduction of the intended language exception or confuse it with the later archived terminal.

Verify the pinned saved receipt without launching a guest or contacting a service:

```sh
python3 -IB verify_saved.py
```

This checks neither hosted storage nor real authorization. It does not certify the retired Linux sandbox's network namespace or writable temporary directory. Do not include it in any count of old scientific workflows.
