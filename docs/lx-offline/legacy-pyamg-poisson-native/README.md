# Legacy PyAMG 64×64 Poisson test

The [old Linux engineering case](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L48-L56) builds `pyamg.gallery.poisson((64,64), format="csr")`, uses genuine `smoothed_aggregation_solver`, and solves for an all-ones reference. It is a separate calculation from the finite-element Poisson cases.

The exact original **PyAMG 5.3.0** Linux wheel (fixed SHA in `wheel-pin.json`) ran the same APIs on an isolated native CPython 3.12.16 host. NumPy 2.3.5 and SciPy 1.17.0 are not a claim of a byte-identical original environment. It returned 4,096 values, residual approximately `4.64974e-11` and largest error `8.93372e-10` in about 28 ms of the measured numerical path. Both are within the old limits `1e-9` and `1e-7`. The matrix contained 20,224 entries, and the independently derived boundary RHS sums to 256 with squared norm 264.

`python3 -IB verify_saved.py` decodes only the saved solution, verifies its SHA-256, and computes a separate zero-boundary five-point stencil and point error without PyAMG, NumPy, SciPy, a guest, or a network. The base64 text is a bounded compressed copy of the numerical solution, not a native library.

For a deliberately authorized native reproduction, copy `native_smoke.py` to a new isolated directory and extract the verified `wheel-pin.json` archive into its `host/` folder. Use native CPython 3.12 with the stated libraries and `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -IB native_smoke.py`. The old sampler does not fix a random seed; check convergence thresholds, not byte equality of unrelated reruns. This produces only native evidence.

## Scope and next native gate

[The exact source build](https://github.com/pyamg/pyamg/blob/v5.3.0/setup.py) uses pybind11. The run loaded eight genuine PyAMG native modules (including relaxation and smoothed aggregation). The original manylinux x86-64 wheel cannot be used in WASI, and the inspected public wasi-python donor ZIP contains no PyAMG. No substitute solver is treated as PyAMG. The next step needs an ABI-matched Pybind/CPython/NumPy native profile and SciPy sparse compatibility in the same WASI target; the source and native registration then need an actual result. This is not a WASI run, current L1 support, or retained-result evidence.
