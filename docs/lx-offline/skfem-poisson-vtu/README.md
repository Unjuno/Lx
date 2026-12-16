# Engineering-v1: Poisson solve and binary VTU recovery

This operation reuses the [original Linux workload](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py), not the Linux runtime. It solves −Δu = 4π² sin(πx) sin(πy) on the unit square, with zero Dirichlet data. The known solution is 2 sin(πx) sin(πy).

- Use `MeshTri().refined(3)`, P1 elements and degree-five quadrature in **scikit-fem 11.0.0**, then `scipy.sparse.linalg.spsolve` on the condensed system.
- Write the field through genuine [meshio 5.3.5 VTU APIs](../meshio-vtu/README.md), read it back and compare all coordinates, triangles and nodal values. The XML uses inline zlib-compressed binary arrays, not a substitute ASCII format.
- The original configuration bytes are embedded in [probe.py](probe.py). The writable path is replaced by an in-memory stream. To stay within stdout limits, the producer returns one JSON record with metrics and a losslessly compressed VTU (`vtu_zlib_base64`). It does not exercise the retired named-file job API, persistent storage, or Sites.

## Results

| Check | Recorded result |
| --- | --- |
| [Original offline WASI start](receipts/started.json) → [terminal](receipts/terminal.json) | One guest, exit 0, no stderr; 421,485,481 / 650,000,000 fuel |
| Timings and limits | 4.0065 s including Node startup; 40 MiB initial / 96 MiB maximum linear memory, not peak usage |
| Returned data | 2,177 / 4,000 bytes stdout, including all 2,420 bytes of VTU XML after unpacking |
| Grid | 81 nodes, 128 triangles, 49 free unknowns |
| L² error by quadrature | Guest 0.042267342667656846; [host](host.json) and old Linux reference 0.04226734266765678 |
| Independent integral of the guest field | L² error 0.04226561474781879 |
| Maximum discrepancies | Load residual 4.57038 × 10⁻⁸; spectral solution 1.50104 × 10⁻⁷ |

The guest used the pinned v35 tar, **not** a second run on recovered public inputs. Both the tar route and a recovery-directory layout made from the same archived bytes passed static preflight. Swapping the two mounted ZIPs was refused. No deployment or full-package compatibility is implied.

Verify the saved result first, from this directory, with no guest:

```sh
python3 -IB -c 'import json;print(json.load(open("receipts/terminal.json"))["stdout"],end="")' | python3 -IB oracle.py
python3 -IB oracle.py < host.json
```

SHA-256: [started](receipts/started.json) `d0b5a150f0ae4d1523f896c21b61b1a063dfff2889c70a8a6407d688fdaf8a51`; [terminal](receipts/terminal.json) `b531a6649657ba85ee24bdcd1a50fbd73e0c521d413265e0d5b7246fe9c1bfda`.

## Independent reference

[oracle.py](oracle.py) uses only the Python standard library. It decodes the outer envelope and VTK block headers independently, checks the 9 × 9 grid and every triangle, then verifies all 32 boundary and 49 interior values.

For grid step h = 1/8 the P1 stiffness matrix on this triangulation is the five-point operator (diagonal 4 and axial neighbours −1). A vertex hat is the centered box spline with segment directions (h,0), (0,h) and (h,−h). Integrating a plane wave against it gives h² times three sinc factors, one for each direction. With sinc(t) = sin(t)/t, the exact load at (ih,jh) is

```text
2π²h² sinc(πh/2)² [sinc(πh) cos(πh(i−j)) − cos(πh(i+j))].
```

The verifier solves that discrete system by a tensor sine basis with eigenvalues 4 − 2cos(πkh) − 2cos(πℓh). It uses the P1 mass matrix and the exact load to integrate the squared error of the recovered field. The reference integrates the source exactly, whereas the producer uses the original finite quadrature, so the two numerical estimates need not agree bitwise.

Acceptance: maximum load residual < 2×10⁻⁷, modal discrepancy < 10⁻⁶, degree-five L² error within 10⁻¹¹ of the [Linux value 0.04226734266765678](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/ENGINEERING.md), independent L² < 0.05 and difference between estimates < 2×10⁻⁶. These are fixture-specific tolerances.

## Public reconstruction

Use Python 3.12.16 with zlib 1.4 for the byte-pinned archives. From the LX checkout root:

```sh
set -eu
work=$(mktemp -d)
task=docs/lx-offline/skfem-poisson-vtu
git clone --depth 1 --branch v5.3.5 https://github.com/nschloe/meshio.git "$work/meshio"
git clone --depth 1 --branch 11.0.0 https://github.com/kinnala/scikit-fem.git "$work/skfem"
test "$(git -C "$work/meshio" rev-parse HEAD)" = b2ee99842e119901349fdeee06b5bf61e01f450a
test "$(git -C "$work/skfem" rev-parse HEAD)" = f598e787feadcc63f077e41bf95d93a784f6c172
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile meshio
python3 -IB docs/lx-offline/meshio-vtu/build.py "$work/meshio" "$work/project.zip"
python3 -IB "$task/build_source.py" "$work/skfem" "$work/dependencies.zip"
python3 -IB "$task/gate.py" --runtime "$work/runtime" \
  --project-zip "$work/project.zip" --dependencies-zip "$work/dependencies.zip"
```

Expect `preflight`, `instances: 0`. This checks the same compact ABI, original loader and shims without compiling or running a guest. Use the meshio profile, not the default ODE loader. The pinned v35 tar can be passed as the positional argument instead of `--runtime`. For an independently authorized fresh run only, reconcile any prior jobs, use Node v24.24.0 and add `--run --journal /path/to/new/durable/directory`. Never retry an unresolved attempt or reuse a prior journal.

Host-only comparison with NumPy 2.3.5 and SciPy 1.17.0:

```sh
PYTHONPATH="$work/project.zip:$work/dependencies.zip" python3 -BP "$task/probe.py" | python3 -IB "$task/oracle.py"
```

The 71,156-byte meshio archive retains its MIT license and uses the [documented stream and registration adaptations](../meshio-vtu/README.md). The 143,459-byte scikit-fem archive carries the BSD-3-Clause license and all 135 upstream Python sources, checked by Git blob ID. The scikit-fem builder and manifest originate in [the pinned offline handoff](https://github.com/Unjuno/Lx/tree/4dc75da89dade6f1db636a8d52b55b6fcc14a08a/sites/l1/offline-expansion/continuous/skfem-public-screened). No runtime binaries are committed.
