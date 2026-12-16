# Typed hydraulic column: groundwater heads and signed flows

Solve the steady one-dimensional hydraulic balance for an interconnected column. This is a different use of the original SciPy tridiagonal solver, coupled to genuine NumPy typed binary read/write. Edge conductance already includes geometry and material permeability; hydraulic head is in mm, flux/recharge in µL/s. Flow is positive left-to-right: `Q_i = C_i(H_i-H_{i+1})` and `Q_i-Q_{i-1}=R_i` internally. A zero conductance is a sealed interface.

**Input:** a data-only project JSON carrying actual NPY v1.0 bytes (base64 for transport), not a JSON numeric surrogate. The NPY is C-contiguous little-endian signed int16 with two columns: all edge conductances (µL/s/mm), and corresponding signed interior recharge with the final row set to zero. Two integer boundary heads are in JSON. Bounds: 3–8 edges, ≤2 closed edges, 0–10000 conductance, −100…100 recharge, ±100000 mm boundary heads, and ≤32 edges across ≤6 cases. The parser checks exact dtype, layout, header, byte length and limits before calling `numpy.load(..., allow_pickle=False)`. No object dtype, binary path lookup, time-varying groundwater, pressure-dependent flow or 2D/3D geometry.

**Output:** solved cases contain exact NPY bytes of a little-endian float64 vector, heads left-to-right followed by all edge fluxes. Field counts and SHA-256 are returned beside base64. A closed island with nonzero net recharge cannot be steady; a balanced island has no unique absolute head. Both are explicit no-field outcomes. `recover_fields.py` independently certifies a saved acceptance/result pair before writing byte-identical `.npy` files into a new directory.

The independent [reference](verify_workload.py) decodes NPY without NumPy, derives exact flows from cumulative recharge and boundary drop (not elimination), and checks every head, flux, mass balance, constitutive law and output hash. Host SciPy/NumPy passed four solved cases and both island outcomes, max solution error 5.685e-14 and mass residual ≤1.137e-13; seven bad inputs were refused. The [host recovery test](host-project-certifier-smoke.json) certified the simulated receipt and reconstructed four independently reloaded float64 vectors (2,916-byte stdout); it is not a guest terminal. Fixtures regenerate with `python3 -B make_example.py` and use no bundled binaries.

## Cold preparation and saved-field recovery

```sh
p=docs/lx-offline/typed-darcy-column
w=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$w/runtime" --profile integration
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$w/prepared" \
  --request-id public-v38-typed-darcy-once --runtime-build "$(node "$gate" --scipy-typed-darcy --runtime-build)"
node "$gate" --scipy-typed-darcy "$w/runtime/ode.wasm" "$w/runtime/integration-base.zip" "$w/runtime/loader.mjs" "$w/prepared"
# After a separately authorized run: use the original stored exchange, never resubmit it.
python3 -IB "$p/recover_fields.py" "$w/prepared" accepted.json result.json "$w/fields"
```

[Zero-instance admission](preflight.json) pins the exact 7,563-byte project on the unchanged v38 runtime (96 MiB maximum linear memory, 650M fuel, 4,000/2,000 stdout/stderr bytes). The separately executed WASI result is recorded below. Separate predecessor evidence verifies the original [banded solver](../banded-systems/terminal.json) on the same runtime. No native build or Site change.

## Verified offline typed result

Original SciPy 1.18.1 solve_banded and NumPy 2.5.4 loaded four solved int16 input arrays, produced four float64 fields, and returned no field for either island case. The independent exact Fraction reference verified all head and flux values; largest absolute deviation was 5.685e-14 in the reported units and worst mass-balance residual was 1.137e-13 µL/s. One guest stopped with exit 0, empty stderr, 2.517 seconds and 307,231,358 fuel. [START](started.json) and [terminal](terminal.json) preserve the same saved result across two reads.

The tracked terminal is **redacted evidence**: it publishes the SHA-256 and byte length of the original terminal and both matching stdout captures, plus field hashes, shape/count metadata and the independent certificate. It intentionally omits the actual output NPY payloads. [Redaction](redact_terminal.py) verifies the original stdout digest against the certificate before removing both copies. The [recorded recovery](recovered-fields.json) proves that four exact SHA-256 matches were independently reloaded as shape `(9,)`, dtype `<f8`; the rational values and residuals are reference/witness data, not the original binary records.

To recover arrays from an authorized saved job, provide its **original** acceptance and result (with stdout) to `recover_fields.py` as shown above. The redacted repository terminal cannot substitute for the original receipt. Keep that original separately if the resulting field files are needed; neither evidence inspection nor recovery launches WASI. No Sites or hosted file API was used.
