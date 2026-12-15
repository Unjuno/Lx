# LX legacy SciPy/HiGHS gate (offline)
 
**Result: blocked, not a SciPy linprog pass.** An exact numerical equivalent was previously available but is irrelevant to this API gate. No Sites access, production changes, package install, or unrestricted execution.

## Same LP and oracle

The historical [fixture](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L14) runs `scipy.optimize.linprog([1,2], A_ub=[[-1,-1]], b_ub=[-3], bounds=(0,None), method='highs')`.
For x,y≥0 and x+y≥3, x+2y≥3+y. Equality at 3 forces y=0 and x=3; thus optimum (3,0), objective 3 and constraint slack 0. The historical [PASS](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verification.jsonl#L4) combined it with an independent 1-variable public `highspy` test; this report addresses the SciPy call only. Historical installed SciPy 1.15.3 and separate highspy 1.10.0. A local host-only cross-check using SciPy 1.17.0 returned (3,0), objective 3, slack 0, status 0.

## Where the archived LX build stops

- The exact pinned local WASI archive's `scipy/optimize/__init__.py` exposes nine-file root/fmin support, no linprog. No `scipy/optimize/_linprog*.py` or `scipy/optimize/_highspy/` member. This is observable without executing guest code.
- One archived CPython 3.15.2 / LX WASI attempt (no dependencies, 350M diagnostic fuel) printed a control `scipy.linalg._fblas=1` and both `scipy.optimize._highspy._core=0` and `_highs_options=0` with `_imp.is_builtin`, then stopped during import at the exact fuel cap, exit 124, empty stderr. It never observed an ImportError or solved the LP. This probe does not measure the required fuel if correctly built.
- The source and compiler are not the missing component. Retained SciPy 1.18.1 Meson WASI build has actual wasm32-wasi static archives exporting `PyInit__core` and `PyInit__highs_options` and a thin C++ `libhighs.a`, with generated HiGHS 1.12.0 config. Both symbols appear in retained full WASI command. That command is 84,743,394 B raw or 46,674,573 B without custom sections; it has 640 initial / 1536 maximum pages, but no LX `__l1_remaining` export. It is **not** a runnable LX candidate; do not bypass fuel validation. 32 MiB was an older *experimental build* target, not inferred as the current raw WASM cap.
- The first build gap is inclusion of the compiled real bindings in the **metered LX** CPython dotted-name inittab plus staging the genuine SciPy Python modules. The standalone manylinux `highspy` wheel, a bundle with only Python files, or a different LP solver cannot close it.

## Bounded next build

1. Use pinned SciPy 1.18.1 [official commit](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc), with [its pinned HiGHS submodule](https://github.com/scipy/HiGHs/tree/4f96ee8f40b2d3a46e00d6137d5eb31044680776) and the same WASI SDK 34 / CPython 3.15.2 / NumPy 2.5.4 cross-build settings. Reuse available pinned archives or rerun the scoped existing SciPy step 57. Its curated LX link must add `scipy.optimize._highspy._core`, `scipy.optimize._highspy._highs_options`, and dependencies to actual CPython inittab using the existing package-context wrapper, duplicate-symbol and ABI checks. Do not merely copy the ar archives into the guest ZIP. Preserve the current registered modules.
2. Stage unchanged official `_linprog*.py`, `_highspy/{__init__,_highs_wrapper}.py`, plus import closure. Expose the genuine export from the curated init without replacing its solver or deleting existing APIs. [Upstream `_linprog.py` imports](https://github.com/scipy/scipy/blob/e4e854eaa8f18d807cd3496028e257e36caa93cc/scipy/optimize/_linprog.py#L16-L31) include old-method modules even for HiGHS. `_linprog_rs` needs the real `_bglu_dense` builtin and `_remove_redundancy` imports `scipy.linalg.interpolative`; verify its native `_decomp_interpolative` dependency and both sparse/linalg APIs, rather than assuming all appear in the curated build. Both auxiliary WASI archives are retained. HiGHS [Meson build](https://github.com/scipy/scipy/blob/e4e854eaa8f18d807cd3496028e257e36caa93cc/scipy/optimize/_highspy/meson.build) links internal SciPy bindings and its fork, not standalone PyPI highspy. Preserve upstream licenses and content hashes.
3. Apply existing allowlist, process isolation, 96 MiB memory maximum, callable fuel export and pinned host-side metering, input/output and transfer/size checks. Do not run unmetered binaries. Local release acceptance requires one real job containing the **unchanged** SciPy call in `legacy_linprog.py`, `exit=0`, no termination, complete output, fuel ≤650M, (3,0), objective 3, status 0, feasibility and no regression of existing paths. Full-image size, import cost and HiGHS initialization under the confined runtime remain open; do not broaden permissions or substitute a host engine.

## Reproduce the archived diagnostic
 
Run offline:
```sh
timeout 24s node verify_archived_wasi.mjs LEGACY_RUNTIME_DIR
```
The runtime directory is the archived non-production WASI fixture with `site-wasi-runtime.mjs`, its pinned shim, `python315-metered.wasm.gz` and `research-integrated.zip.gz`. The JavaScript runner validates raw hashes and holds the historical 96 MiB limit in the pinned module. It injects an unused zero-length local font table only for this non-plot probe; this does not assert plotting capability. Its final JSON describes the *guest* exit; the diagnostic process can exit normally while guest fails. `offline-evidence.json` is historical actual evidence, not a prediction for a later build.
