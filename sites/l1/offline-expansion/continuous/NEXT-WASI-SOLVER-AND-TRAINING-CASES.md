# Next offline WASI tests: HiGHS and LightGBM training

**Status:** Test specifications, not WASI test results. Neither test below has run in an LX guest. No claim of package parity or hosted availability.

## SciPy HiGHS: distinguish MILP from continuous relaxation

Use SciPy 1.18.1's original [public MILP implementation](https://github.com/scipy/scipy/blob/e4e854eaa8f18d807cd3496028e257e36caa93cc/scipy/optimize/_milp.py) with its vendored HiGHS 1.12.0. This is not the older Linux `highspy` distribution. Before guest execution, verify the genuine static registrations for `scipy.optimize._highspy._core` and `._highs_options`, the Python startup dependencies, and admission by the unchanged offline WASI loader.

Minimize `-3*x - 2*y` subject to `2*x+y <= 4`, `x+2*y <= 4`, and nonnegative variables. Require successful finite results on both calls, on one thread:

| Integrality | Expected point | Expected minimum |
| --- | --- | --- |
| Both integer | (2, 0) | -6 |
| Both continuous | (4/3, 4/3) | -20/3 |

Check absolute objective, point, feasibility and (integer case only) integrality errors at 1e-7. Record the solver status and exact artifact identities. Enumerating the six feasible integer points gives a unique optimum. Multiplying the two row constraints by 4/3 and 1/3 respectively gives the continuous bound, attained at their intersection. These are reference calculations, not observations from the solver.

## LightGBM: one genuine guest training update

Use the original [LightGBM 4.6.0 C API](https://github.com/microsoft/LightGBM/blob/v4.6.0/src/c_api.cpp). Build a dense eight-row, one-feature dataset: x=0 through 7; labels [0,0,0,0,2,2,2,2]. Configure deterministic serial CPU fitting, regression, one iteration, maximum depth 1, at most two leaves, learning rate 1, no initial averaging, and explicitly permit small leaves/bins. Require a transition from zero trees to one and verify two distinct leaf IDs. At query [1.5, 3.5, 5.5, NaN], the native reference is [0, 0, 2, 0] within floating-point tolerance (proposed absolute tolerance 1e-12). No model input or embedded split/leaf is allowed. Keep the existing [WASI scoring evidence](native-lightgbm-runtime/) separate; it loads a model, not a trained-in-WASI result.

The upstream build includes networking sources. Validate the training link against the original WASI admission limits; an unsupported dependency is a blocker, not a reason to fake symbols or widen permissions. Neither a host-trained model nor the previously verified guest scoring passes this test.

For both cases: confirm no prior started receipt before one fresh, uniquely identified guest attempt. Record provenance, admission, execution status and actual output separately. If a start exists without a terminal result, reconcile it rather than rerunning.
