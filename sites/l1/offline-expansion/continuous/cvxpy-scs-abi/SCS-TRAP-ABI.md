# SCS SOC: one measured offline trap and ABI follow-up

The exact fixed fixture `cvxpy_scs_soc.py` (SHA-256 d0cbf41851b9eecc986570fbee6df2d94aaff62d5029324de0bbeec2093cbfb8) was submitted once with metered module cf237e18…, CVXPY Python ZIP 3289ffc0…, project ZIP ff3a57a5…, and offline runner 88a357e9…. The shim recorded exit 1, `runtime_trap`, 401,949,970 of 650,000,000 ticks, 3.600 s including setup, no stdout or stderr. This was **not fuel exhaustion**. No primal value, dual, status or solver backend was observed. The independent exact oracle (3,4,5), duals (-1/5,1), does not establish a successful SCS solve.

Preserve the original attempt and terminal unchanged (SHA-256 fa210f1a59fcc1ad17a829c8ada35c45035bb22094e6a997558a037972812adc and 592db207344030e8620dd6ede4fb8acdce145d0bd05c111cb3a36491d6753cf3 respectively). Do not replay this failed binary.

## Verified ABI mismatch, not a recorded trap frame

CPython 3.15.2 defines `PyCFunction` as a two-argument callback in `Include/methodobject.h`; `Objects/methodobject.c` dispatches `METH_NOARGS` with self and NULL. The compatibility trampoline applies only under Emscripten, not the WASI build. SCS 3.3.2's `scsmodule.h` registers `version`, `sizeof_int` and `sizeof_float` as `METH_NOARGS` even though their C definitions accept one argument. The original Python wrapper calls these upon import, starting with `version()`. A Wasm indirect call cannot silently drop the extra argument. This makes the mismatch a strong explanation for the observed trap, but the original shim supplied no frame and the cause still requires a distinct corrected WASI run.

`stage_scs_noargs.py` adds an unused second C argument to these three callbacks only, in a fresh candidate. It verifies the input hash and proves exact source restoration upon removing the three added arguments. Numerical functions and the previous signal policy are unchanged. This packet contains no binaries or upstream source redistribution; it does not imply hosted execution or an SCS compatibility pass.
