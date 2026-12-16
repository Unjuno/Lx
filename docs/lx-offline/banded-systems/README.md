# Banded diffusion and stiffness systems using original SciPy

Use the matrix's narrow bands rather than constructing a dense matrix to solve a one-dimensional diffusion, advection or stiffness calculation. The [Linux acceptance](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py) validated a dense 2-by-2 `scipy.linalg.solve`, not banded storage, pivoting, or several right-hand sides. This extends the scientific workload without duplicating the [matrix-free inverse](../matrix-free-lsmr/README.md), which solves a different least-squares problem.

The input is data-only: order 3–24, at most two diagonals on either side, one to three simultaneous RHS columns, bounded finite decimal values and at most 72 aggregate solution scalars. Bands are ordered by diagonal offset `j-i`; each contains precisely `n-abs(offset)` valid values, without padding. Symmetric input supplies exactly one triangle. Original `scipy.linalg.solve_banded` and `solveh_banded` are called with LAPACK's compact layout. Singular and non-positive-definite cases return no solution. We do not claim condition-number bounds, generic sparse formats or arbitrary wider systems.

The unchanged public v38 integration core already includes `scipy/linalg/_basic.py` exact upstream Git blob `1be7b237445f0c3f1bcbd8f7a9993e8fa6bf7d54`, SHA-256 `2f1fd4a6f90744695655b2c63c5a22f4e3379944e5b7bb5a7589151860d2cd7b` at SciPy revision `e4e854eaa8f18d807cd3496028e257e36caa93cc`. The exact WASM contains `_flapack.dgtsv`, `dgbsv`, `dptsv` and `dpbsv` wrapper signatures. This static evidence is supplemented by the verified offline run below.

`python3 -B host_check.py` uses genuine host SciPy. The [Fraction oracle](verify_workload.py) expands bands independently, computes exact determinants/leading minors, and verifies all solution columns and scaled backward residuals. Host observed all four dispatched LAPACK routines, four solved fixtures max error 4.441e-16 and scaled residual 3.701e-17, exact singular and indefinite refusals, and six input rejections. See [host evidence](host-reference.json). No native build or Sites change.

## Zero-instance ordinary LX admission

```sh
p=docs/lx-offline/banded-systems
w=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$w/runtime" --profile integration
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$w/prepared" \
  --request-id public-v38-banded-systems-once --runtime-build "$(node "$gate" --scipy-banded-systems --runtime-build)"
node "$gate" --scipy-banded-systems "$w/runtime/ode.wasm" "$w/runtime/integration-base.zip" "$w/runtime/loader.mjs" "$w/prepared"
```

The [pin gate](preflight.json) accepts the exact 8,182-byte project with **zero instances, calls, claims and terminal writes**. It uses the existing public WASM and decoded standard-library ZIP unchanged, with 96 MiB maximum linear memory, 650M fuel and 4,000/2,000 stdout/stderr caps. The [separate host certifier smoke](host-project-certifier-smoke.json) passed with the stock host LAPACK-backed results in a simulated envelope (925 bytes stdout). The separate actual WASI acceptance is below.

## Verified offline WASI result

One ordinary LX job called the unchanged original SciPy 1.18.1 APIs and passed fixtures for GTSV, GBSV, PTSV and PBSV. All four solution arrays matched the independent Fraction oracle to 2.0e-16 maximum error, and the worst scaled backward residual was 3.334e-17. The singular matrix (determinant zero) and indefinite symmetric matrix (negative leading minor) returned explicit no-solution results. The job exited 0 with empty stderr at 2.158 seconds and 307,032,746 fuel. Repeated result retrieval was identical and did not launch another guest. [START](started.json) and [terminal](terminal.json) use an unchanged public v38 runtime, no replay or hosted Site.
