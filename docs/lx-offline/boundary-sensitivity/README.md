# Boundary-aware model sensitivity

Compute local slopes without evaluating a model outside its valid time interval. The bounded data-only project accepts up to eight cases for saturating exponential or logarithmic responses over [0,4], using genuine `scipy.differentiate.derivative`. It chooses forward or backward stencils near an endpoint and checks the actual min/max of every evaluation, rather than stereotyping a boundary as safe. It returns no numeric derivative on nonconvergence. No arbitrary callbacks, model evaluation outside the domain, or generalized Jacobian/Hessian claim.

[Legacy Linux acceptance](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py) covered dense solve and HiGHS LP, not domain-boundary sensitivities. This workflow extends that numerical scope; its fixtures are new.

## Cold reproduction, no guest by default

```sh
p=docs/lx-offline/boundary-sensitivity
w=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$w/runtime" --profile integration
mkdir "$w/src"
rev=e4e854eaa8f18d807cd3496028e257e36caa93cc
for f in __init__.py _differentiate.py; do
  curl -fLsS "https://raw.githubusercontent.com/scipy/scipy/$rev/scipy/differentiate/$f" -o "$w/src/$f"
done
python3 -IB "$p/build_overlay.py" "$w/src" "$w/runtime/integration-base.zip" "$w/derivative.zip"
python3 -B "$p/host_check.py" "$w/derivative.zip"
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$w/prepared" \
  --request-id public-v38-derivative-once --runtime-build "$(node "$gate" --scipy-boundary-sensitivity --runtime-build)"
node "$gate" --scipy-boundary-sensitivity "$w/runtime/ode.wasm" "$w/derivative.zip" "$w/runtime/loader.mjs" "$w/prepared"
```

The ZIP adds two exact upstream Python files and changes no existing member. The public donor already includes SciPy's iterative engine, _RichResult, array capability/dtype logic, vendored array-api-extra, and _testutils. The native NumPy and SciPy root _ccallback belong to the WASI runtime; no new compiled dependency was identified. A **host-only** CPU probe must use a scoped SciPy root (the donor's WASI-native _ccallback cannot run under native Python), and mount donor files on a normal directory (_external is an implicit namespace; raw CPython zipimport without directory entries does not expose it). No change to the actual worker or its loader namespace handling was made.

[Host evidence](host-reference.json): exact donor SciPy 1.18.1 Python modules, host NumPy, seven converged, no out-of-domain evaluations, 11–13 model evaluations per case, maximum absolute error 4.663e-12 against 80-digit Decimal derivatives, six invalid inputs refused. [Zero-instance admission](preflight.json) pins the data-only project and actual offline LX worker; instances, callbacks, claims and terminal writes are all zero. No target execution, native build, or Site change.

## One verified offline WASI job

The [original terminal](terminal.json) records one stopped guest with exit 0 and empty stderr, 1.831 seconds and 284,987,717 fuel. A second result read returned the same job without another launch. The original integrated host certifier failed after the successful guest because the strict parser's hooks were named `reject` and `duplicates` instead of the long shared-tool names. We retained the original terminal unchanged. The following **host-only** command maps the same strict hooks by name and certifies only preserved data; the workload, manifest, runtime and receipts do not change:

```sh
python3 -IB "$p/certify_saved.py" "$w/prepared/project.zip" "$p/terminal.json"
```

The [independent recertification](recertified.json) matched all seven original SciPy WASI results against the 80-digit analytic reference. Maximum absolute error was 1.819e-12; every one-sided/centered sample stayed in [0,4], with 11–13 model evaluations. No guest was replayed and no hosted Site was contacted.
