# Original serial Sobol sensitivity example

The [original Linux engineering smoke](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py#L104-L112)
calls real SALib `sample.sobol` and `analyze.sobol` with seed 8, 512
base samples, two uniform variables, no second-order terms, and the original
response `x+2*y`. No additional dataset, parallel execution or arbitrary model
is part of this fixture. The independent variance ratio is
`(1/12,4/12)/(5/12) = (1/5,4/5)` for both first-order and total indices.
The legacy tolerance is 0.04 absolute.

[Native evidence](host-evidence.json) used the **unmodified** SALib 1.5.1
wheel and original pinned dill/multiprocess wheels, with different NumPy/SciPy
versions from Linux. Its four indices matched the archived Linux result.

## Separate public WASI donor

[Saved terminal](public-wasi-evidence.json) records one genuine guest on the
pinned **wasi-python 0.1.7 / Wasmtime 51.0.0** snapshot. Same 2,048 model
evaluations and four recorded indices as the original. The maximum deviation
from the analytical ratios was `2.243885e-5`, and the guest completed in
4.503 s with exit 0, no stderr or truncation. It used 12,903,187,190
Wasmtime fuel, whose units are not interchangeable with the LX meter.
192 MiB was the selected limit, not a measured memory peak.

The layout keeps the original numerical implementation and applies three
recorded compatibility edits: defer imports used only for multiprocessing
in two modules, and pass an array instead of a list to pandas' same
group-name operation. Missing process support is not simulated. The unrelated
1,983,116-byte direction table for the legacy sequence generator is omitted
from this bounded directory; `sample.sobol` uses SciPy QMC. Two earlier
package-preflight checks stopped before guest startup.

The separate public donor includes the genuine SciPy statistics/QMC support;
the tested original LX source-derived compact donor does not. No release of
this candidate has checked hosted L1 execution, transfer, result lookup or
retention. SciPy/NumPy versions differ from legacy Linux. Do not count this
as full SALib compatibility, production functionality, or recovery evidence.

## Recheck and prepare locally

- `python3 -IB verify_saved.py`: exact saved-result SHA, original metrics,
  independent bounds, zero new guests.
- `python3 -IB prepare.py /path/to/salib-1.5.1-py3-none-any.whl`: prepares
  the exact 1,136-byte project and 328,022-byte read-only source directory
  in memory. `--write ABSENT_LOCAL_DIR` writes only a local copy.
  Preparation does not submit jobs. This source directory is above the
  ordinary single-put limit; production upload is untested.
