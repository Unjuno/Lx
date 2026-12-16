# Original SciPy graph Laplacian for network smoothing

Construct a graph Laplacian or apply it directly to vertex measurements. For example, evaluate the local roughness of measurements collected on connected sensors without computing an eigendecomposition. Supports bounded dense finite nonnegative weights, in- or out-degree, symmetrization by adding reverse weights, and normalized or unnormalized forms. Self-loop weights do not affect the result. For normalization, a zero chosen degree uses scale one and diagonal zero, including zero-out-degree vertices in a directed graph. Directed normalized operators are not presented as symmetric positive semidefinite.

The [source recipe](build_graph.py) pins SciPy [e4e854ea](https://github.com/scipy/scipy/tree/e4e854eaa8f18d807cd3496028e257e36caa93cc) and mechanically extracts its unchanged public dispatch, dense array and callable application kernels. The LX wrapper accepts finite real NumPy arrays prepared from 1–12 vertices and 1–4 signal columns; sparse matrix formats and arbitrary operators are not supported. No native graph backend or shortest-path implementation is supplied.

The [independent oracle](oracle_graph.py) counts directed weighted degrees directly, constructs signed coefficients using 70-digit Decimal square roots, and verifies both returned matrix and callable products. For symmetrized unnormalized input it also checks the identity xᵀLx = Σ w(i,j)(x(i)−x(j))² over unordered edges. [Host evidence](host-reference.json): seven cases, maximum numerical error 8.34e-16, self-loop invariance, and five invalid-input refusals. The degenerate fixtures include isolated vertices, only self-loops, and a single vertex.

For a clean reproduction, fetch the pinned `scipy/sparse/csgraph/_laplacian.py` into `src`, copy these scripts to a temporary work directory, and run `python3 -IB build_graph.py src ghost/scipy` then `python3 -B host_graph.py`. Host proof only; no target guest, native build, or hosted change.

## Ordinary offline LX job

```sh
p=docs/lx-offline/graph-laplacian
work=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile integration
mkdir "$work/src"
rev=e4e854eaa8f18d807cd3496028e257e36caa93cc
curl -fLsS "https://raw.githubusercontent.com/scipy/scipy/$rev/scipy/sparse/csgraph/_laplacian.py" -o "$work/src/_laplacian.py"
python3 -IB "$p/build_graph.py" "$work/src" "$work/runtime/integration-base.zip" "$work/graph.zip"
gate=docs/lx-offline/integration-project/run_project_wasi.mjs
python3 -IB "$p/project_tool.py" prepare "$p/example.json" "$work/prepared" \
  --request-id public-v38-laplacian-once --runtime-build "$(node "$gate" --scipy-graph-laplacian --runtime-build)"
node "$gate" --scipy-graph-laplacian "$work/runtime/ode.wasm" "$work/graph.zip" "$work/runtime/loader.mjs" "$work/prepared"
```

The last command is [zero-instance admission](preflight.json). This job returns the Laplacian matrix, the original callable product and both degree/scale arrays, not a sparse object. The independent verifier separates incoming/outgoing degrees, checks the normalization for zero selected degree and records both graph energies as exactly 36 in the symmetric fixture. The profile replaces only three pinned scoped ZIP entries and checks the archive for duplicates; the base runtime and other profiles remain unchanged.

## Verified offline WASI result

The one pinned ordinary job passed all seven fixture classes. Incoming and outgoing degrees and unnormalized coefficients were exact; the independent Decimal reference agreed with normalized coefficients and callable matrix application to a maximum absolute difference of 8.34e-16. Both symmetric graph energy calculations gave exactly 36. The job stopped normally and a second read recovered the same result without another guest. It used 178,787,911 fuel and 1.703 seconds of guest time. See [START](started.json) and [terminal receipt](terminal.json). These are offline LX results, not hosted deployment or production verification.
