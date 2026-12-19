# Corrected legacy HiGHS base smoke, with a countercheck

The [immutable original source](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L14)
models **minimize x with 2 <= x <= 10** using highspy, then solves a
separate SciPy `linprog(method="highs")` case. The model readback here
verifies the column bounds [0,10], lower row bound 2, coefficient 1,
and cost 1, as well as the exact optimum x=2 and objective 2. A separate
cost −1 counterexample reaches x=10 and objective −10, demonstrating
the upper bound and objective matter. It was not part of the old suite.

For the second case, the constraints are nonnegative x,y with x+y>=3.
The objective x+2y is at least 3, with equality only at (3,0). Both
original recorded scalar conditions are verified here.

The host run used the **actual highspy 1.10.0** original locked wheel
`ebdb29b61c4903ac925282c08cdc33b92b1a43620f9d67aeb191e402388786ee`
and authentic SciPy 1.17.0 (not the original Linux SciPy version).
The public **wasi-python 0.1.7 / Wasmtime 51** donor used the same
mathematical models and verified readback through SciPy 1.18.1's real
vendored HiGHS **1.12.0**, not the old highspy package or a stable public
replacement API. That one corrected local guest completed in 2.514 s
using 4,598,221,190 Wasmtime fuel, without trap, stderr or truncation.
That fuel is not interchangeable with LX meter units.

An earlier transcription omitted the upper bound and objective on the
first model. It returned the same x=2 and **does not count** as evidence
of the original first model; the exclusion is explicitly recorded.
The corrected runs are distinct local experiments, not retries of a
hosted or unknown job. Official L1 admission, runtime packaging and
result retention were not verified in either case. No deployment,
external job or spending was made.

`python3 -IB verify_saved.py` verifies both corrected records without
starting a guest. See `workload.py` for the exact shared model source
and representation change.
