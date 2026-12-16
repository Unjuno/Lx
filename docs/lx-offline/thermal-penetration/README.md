# Thermal penetration into a semi-infinite solid

Compute how far an instantaneous fixed surface temperature step penetrates a homogeneous, initially uniform half-space. This is useful as a short-time benchmark for the original [legacy spatial heat/Poisson engineering path](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py). It is a distinct transient benchmark, not the original finite-element fixture or the [surface-temperature inverse](../heat-flux-inverse/README.md).

For depth `z` (m), elapsed time `t>0` (s), diffusivity `α` (m²/s), conductivity `k` (W/m/K) and signed step `ΔT` (K), let `η=z/(2√(αt))`. Original SciPy `erfc(η)` gives the fraction of the step at depth. `erfcx(η)` reports the scaled tail independently without exponentiating the observed tail in SciPy. The returned inward flux is `kΔT exp(−η²)/√(παt)` in W/m², and heat stored per area from the surface is `2kΔT √(t/(πα))` in J/m². Cooling is negative; a zero step gives zero temperature rise, flux and energy. At the surface, quadrupling time halves flux and doubles stored energy.

The data-only parser bounds all fields and rejects negative depth, zero or negative time/diffusivity, nonpositive conductivity, nonfinite values, and reduced depth beyond 12. This is a fixed Dirichlet step on a semi-infinite medium: no finite slab, varying coefficients, convection/radiation boundary, contact resistance, phase change, or initial transient at exactly zero time. The reduced-depth cap is a scope limit, not a mathematical constraint of SciPy.

Run `python3 -B host_check.py` here. The [independent 250-digit Decimal oracle](verify_workload.py) computes π by Machin's formula, obtains erfc by integrating the power series of the Gaussian, and tests far-tail relative error, depth monotonicity, heat balance in SI units, cooling and zero-step cases. The series stops on its decreasing alternating tail with truncation bounded by the next term; guard digits address subtraction near one. Original host SciPy 1.17 passed seven cases to maximum 3.404e-16 scaled error, including `η=12` ratio `1.3562611692e−64`, and seven input refusals. [Host evidence](host-reference.json).

The public compact integration donor's SciPy special initializer SHA-256 is `2296f9c1b62c5ecd965a8cfaa59709b0a11a9107863f04cd9a1ff09f814b88bd`; it imports the original `_ufuncs`. The pinned WASM contains original erfcx bindings. Those are static availability checks, not an execution result. No native rebuild or Sites change.

## Zero-instance ordinary LX admission

```sh
p=docs/lx-offline/thermal-penetration
w=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$w/runtime" --profile integration
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$w/prepared" \
  --request-id public-v38-thermal-penetration-once --runtime-build "$(node "$gate" --scipy-thermal-penetration --runtime-build)"
node "$gate" --scipy-thermal-penetration "$w/runtime/ode.wasm" "$w/runtime/integration-base.zip" "$w/runtime/loader.mjs" "$w/prepared"
```

The [gate](preflight.json) checks the exact 4,736-byte project and existing v38 runtime with zero instances, callbacks, claims and terminal writes. Maximum linear memory 96 MiB, 650M fuel and 4,000/2,000 stdout/stderr bytes. No runtime bytes or worker code were changed. The [ordinary certifier's simulated host receipt](host-project-certifier-smoke.json) validates the complete output (1,605 bytes), including rejection when the far tail is replaced by zero, the cooling flux sign is changed, or a nonzero energy is invented for zero step. The actual guest was executed separately, as recorded below.

## Verified offline WASI result

The one pinned project ran original SciPy 1.18.1 erfc/erfcx on the unchanged public v38 runtime. All seven cases passed the independent 250-digit reference with maximum scaled error 3.593e-16. At reduced depth 12, the tiny ratio was 1.3562611692059047e-64 and its scaled ratio 0.04685422101489376. Cooling returned negative temperature step, inward flux and stored energy; zero input returned exact zeros for all three. At the surface, 4× time halved flux and doubled stored energy, as certified. Guest exit 0, empty stderr, 2.337 seconds and 332,508,479 fuel. The second retrieval returned the same result without relaunching. See [START](started.json) and [terminal](terminal.json). No hosted Site was called.
