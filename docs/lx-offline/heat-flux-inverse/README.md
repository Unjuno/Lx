# Invert convective and radiative heat flux with original SciPy

Estimate a surface temperature relative to a known reference temperature using a signed steady-state heat-flux measurement and specified coefficients. Positive flux means heating relative to the reference, negative flux cooling. The scalar model is `q = h (T - T0) + alpha (T^4 - T0^4)`, with temperatures in kelvin, q in W/m², h in W/(m²·K), and effective alpha in W/(m²·K⁴).

For positive temperatures and nonnegative coefficients, the derivative is `h + 4 alpha T³`. Hence the inverse is unique inside the supplied physical bracket when at least one coefficient is positive. The workflow returns explicit `outside-bracket` or `unidentifiable` rather than silently extrapolating. A valid exact bracket endpoint is returned as `bound`. The normalized temperature increment is retained separately to preserve near-zero flux information, and the difference of fourth powers is factored for the solver. This estimates one temperature from known coefficients; it does not jointly infer a heat-transfer coefficient/emissivity or quantify measurement uncertainty.

The [inversion](invert_heat.py) calls true `scipy.optimize.elementwise.find_root`, whose original upstream path has already run in the [binomial profile](../binomtest/README.md). The [independent certifier](oracle_heat.py) uses 80-digit Decimal arithmetic with separately evaluated fourth powers and monotone bisection. The [host fixture](host_heat.py) verifies mixed heating/cooling, radiation-only inversion, tiny flux, an exact bracket edge, outside-bracket/no-identifiability outcomes and four invalid inputs. Worst surface-temperature error in the [host receipt](host-reference.json) is 1.137e-13 K. The tiny-flux case retains a 1.446759259258e-10 K increment rather than rounding it to zero.

Run `python3 -B host_heat.py` from this directory with SciPy 1.17.0 or compatible installed. The host check is distinct from the target measurement below.

## Pinned ordinary offline LX project

```sh
p=docs/lx-offline/heat-flux-inverse
work=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile integration
mkdir -p "$work/src/optimize"
rev=e4e854eaa8f18d807cd3496028e257e36caa93cc
for f in elementwise.py _elementwise.py _bracket.py _chandrupatla.py; do
  curl -fLsS "https://raw.githubusercontent.com/scipy/scipy/$rev/scipy/optimize/$f" -o "$work/src/optimize/$f"
done
python3 -IB "$p/build_overlay.py" "$work/runtime/integration-base.zip" "$work/src" "$work/heat.zip"
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$work/prepared" \
  --request-id public-v38-heat-inverse-once --runtime-build "$(node "$gate" --scipy-heat-inverse --runtime-build)"
node "$gate" --scipy-heat-inverse "$work/runtime/ode.wasm" "$work/heat.zip" "$work/runtime/loader.mjs" "$work/prepared"
```

The last command is [zero-instance admission](preflight.json). The job input and result identify the exact SI units; mislabeled temperature units fail in preparation. The 80-digit project certifier checks independent root, delta and residual, reports exact special statuses, and requires a nonzero small temperature increment to be recovered within relative error 1e-11 on the tiny-flux case. The compact overlay carries four exact upstream optimizer modules and a namespace initializer, not the full `scipy.optimize` API.

## Measured offline acceptance

One actual public WASI guest ran genuine SciPy 1.18.1 elementwise root-finding through repository MCP. The [terminal](terminal.json) records 2.515 s and 287,710,229 of 650,000,000 fuel, normal observed stop, and identical reads of the same saved job. All seven physical/diagnostic outcomes and exact SI unit labels passed the independent 80-digit certifier. Maximum temperature error was 1.137e-13 K and maximum flux residual 8.323e-12 W/m². The tiny-flux case retained a 1.447e-10 K increase to within 9.188e-24 K. No replay or hosted changes.
