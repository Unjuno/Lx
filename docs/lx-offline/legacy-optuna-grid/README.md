# Old Linux Optuna GridSampler case on local LX WASI

The [original Linux fixed case](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L23) uses Optuna's `GridSampler` with seed 4, four points and the objective `(x-2)**2`. A [historical finite grid substitute](https://github.com/Unjuno/Lx/blob/ef673b7a5298699e452f434823231b21d6b450c5/sites/l1/examples/wasi_optuna_grid_fixed.py) is explicitly not Optuna. This preparation uses the [original Optuna 4.3.0 distribution](https://pypi.org/project/optuna/4.3.0/) and the real in-memory `GridSampler`, `create_study` and `Study.optimize`. The verdict does not depend on the earlier substitute.

Native Python used the unchanged wheel and returned the original four completed trials, ordered `[0,1,3,2]`, losses `[4,1,1,0]`, and unique optimum `x=2` with value 0. It is host evidence only. On real local WASI, the [unmodified launch](upstream-wasi-failure.json) stopped during import (exit 1 and truncated traceback). The [separate SQLite probe](sqlite-probe.json) established that this runtime's stdlib wrapper cannot import its native `_sqlite3`. The original Optuna eager import of `sqlite3` is in its [RDB module](https://github.com/optuna/optuna/blob/v4.3.0/optuna/storages/_rdb/storage.py#L17).

The scoped preparation changes only that Python source file: it defers the unused `sqlite3` import via Optuna's existing `_LazyImport`. It neither supplies fake SQLite nor modifies the study, optimizer, sampler or objective. Out-of-scope installation metadata, shell/manpage files and an RDB migration template incompatible with the existing resource allowlist are omitted; license bytes are retained (with permitted extensions where needed). The result certifies only the bounded serial in-memory case, not SQLite/RDB, distributed workers, arbitrary optimization or the entire wheel.

## Measured local WASI and saved result

The [scoped terminal](wasi-terminal.json) records one metered guest, 1.969 s and 335,900,879 of 650M fuel, exit 0 with a complete output. The independent checker evaluates the objective for every integer using no Optuna import and verifies one occurrence per point, completed states, and the exact optimum. It distinguishes the adapted attempt from the known stopped unmodified attempt. A separate read-only call on a fresh in-process connection to **simulated** object storage returned the same job, attempt and output after a +24-hour simulated clock advance. The archive, execution claim and terminal were each written once; no replay occurred.

The test used the indicated Sites source's WASM/loader, tracked public-derived scientific donor `b5f35e71…` (not the actual production R2 archive), and unused plotting placeholders. It used the usual project handler after locally seeding the large, already verified read-only dependency object into **mock** R2. The 1,345,891-byte Optuna directory (222 entries) plus two ZIPs (85,885 and 182,420 bytes) fit the existing directory/dependency slot limits. Hosted transfer of this directory, real R2 and hosted execution/retention remain untested. No new Linux service, network inside the guest, package installation or production request was used.

## Repeat checks and materialize only with authorization

`node run_offline.mjs --verify-saved` verifies the saved evidence without binaries, network or starting another guest.

`upstream-lock.json` names five exact official wheels. Put verified copies in a local `wheel-cache/` directory only if preparing fresh local objects. None of the wheels should be committed. `python3 -IB prepare.py` assembles the original package layout in memory; `python3 -IB prepare_scoped.py` assembles its scoped lazy-import variant. Neither sends requests.

Only if explicitly authorized for a new isolated run, pass the exact source checkout and built WASI directory along with a fresh local journal prefix:

```sh
node run_offline.mjs --run VERIFIED_SITE_SOURCE VERIFIED_DIST_WASI FRESH_JOURNAL_PREFIX
```

Do not use the test request ID for a hosted launch. Missing receipts, an unobserved stop, or expired data are not grounds to rerun the original request.
