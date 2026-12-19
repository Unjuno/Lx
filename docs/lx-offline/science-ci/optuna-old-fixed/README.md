# Original Optuna 4.3.0 fixed GridSampler, public LX CI only

This smoke runs the one [original Linux fixed case](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L23).
It uses Optuna 4.3.0, `create_study`, the real `GridSampler({"x":[0,1,2,3]}, seed=4)`,
`suggest_int("x",0,3)`, and exactly four trials minimizing `(x-2)^2`.
The unchanged earlier [scoped fixture](../../legacy-optuna-grid/) defers only
the unused SQLite import; the in-memory study, sampler and objective are
unchanged. No arbitrary observations, optimizer inputs or storage are exposed.

The five pinned official PyPI wheels total 664,625 bytes. The preparation
accepts either all five exact cached wheels, or one direct read-only GET per
wheel from the fixed official origin in GitHub Actions. It neither follows
redirects nor retries. It verifies the originals and the existing packer and
reproduces only these four files:

| Local input | Bytes | SHA-256 |
| --- | ---: | --- |
| Project, one Python member | 685 | `ac0287252c7a442b705703523fe3a1915aef315df6453b3fdb444305223a13df` |
| LXDIR, 222 members | 1,345,891 | `1fe169411aa5531818bca771478939b0869bf4d5ebc19a7cda55cdc4c9f18e35` |
| colorlog/tqdm ZIP | 85,885 | `83fa7bf6ae60355317f6238b7e01950c556994f973b3e6aa8ca5a7f51e140d64` |
| packaging/typing-extensions ZIP | 182,420 | `c58f882ff52d02e15fa2d578f59a1679c96543c04dbaa18ba1a42d6a8d83812a` |

This is a **CI-only fixed preopen fixture**, not a new hosted API, normal v59/v68
feature or general dependency transport. It uses the public metered WASM and
shim restored by the v59 job, the **original compact Python ZIP**
(`b5f35e71…`, 17,059,767 bytes), not the expanded v59 ZIP, and the public v59
plot assets. The compact ZIP is retained optionally from the already verified
v39 basis during the same restore, with no extra download. The mount loader
is derived from the pinned public v68 loader and admits only these four
approved inputs and one pinned launcher. It shares the previously tested
read-only shim guard, not the Dask input gate. Ordinary loaders and published
inputs are unchanged. In the real guest the launcher must read all four
mounts but be denied a write-mode or read-write-mode open. The 650M fuel and
96 MiB metered-module limits remain unchanged.

The new attempt must stop successfully before its stdout gets written to a
new local disk archive. Two independent read processes must return identical
bytes and the same job, attempt, and runtime identity. The standalone oracle
then derives the losses and checks order `[0,1,3,2]`, losses `[4,1,1,0]` and
best `x=2`, loss `0`. Missing archive is a read-only, non-retryable outcome.
No Sites operation, hosted retention, or named output FD is tested. The
earlier local capture is only a regression input for unit tests, never a
substitute for a fresh guest.

From the repository root, use the existing restore step **once**, adding
`--retain-old-optuna-compact`, then run:

```sh
old=docs/lx-offline/science-ci/optuna-old-fixed
python3 -SIB "$old/test_prepare_optuna_old_ci.py" -v
timeout 65s python3 -SIB "$old/prepare_optuna_old_ci.py" "$scratch/optuna-inputs" --ci-download
python3 -SIB "$old/prepare_optuna_old_loader.py" "$scratch/optuna-loader"
LX_OPTUNA_OLD_PREPARED="$scratch/optuna-inputs" node --test "$old/optuna_old_gate.test.mjs"
timeout 30s node "$old/archived_optuna_old_ci.mjs" run "$scratch/optuna-inputs" "$scratch/optuna-loader" "$scratch/v59" "$scratch/optuna-result"
```

Outside Actions, use `--wheel-cache` with all five exact existing files in
place of `--ci-download`. Omitted input or mismatched bytes stop the replay.
