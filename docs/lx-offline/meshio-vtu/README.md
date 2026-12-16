# meshio 5.3.5 · compressed VTU, offline WASI

[One recorded guest](terminal.json) imported the real `meshio` package, created `meshio.Mesh` objects, called `meshio.write` and `meshio.read`, and summed the recovered nodal temperatures. This is a **VTU-only source build**, not the PyPI wheel, all meshio formats, a Linux execution service, or a Sites deployment.

| Case | Geometry | Recovered fields | Independent verification |
| --- | --- | --- | --- |
| [Original engineering-v1 triangle](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py) | 3 vertices, 1 triangle | temperature `[1, 2, 3]`, sum 6 | 5 binary arrays |
| Extended example | 4 vertices, 2 triangles | temperature `[1, -2, 3.5, 4]`, sum 6.5; cell pressures `[8, 13]` | 6 binary arrays |

The first case uses the original data and operations but a text stream instead of a writable temporary path. [The oracle](oracle.py) decodes the inline binary VTU independently with the standard library (XML, base64, zlib and struct). It checks 45 scalars, including connectivity, offsets, triangle types, coordinates and fields, and separately checks the package readback. The host and WASI both passed. VTU type IDs were Int64 on the host and Int32 on WASI; the integer values matched. This is semantic, not byte-for-byte file parity. This receipt does **not** cover the separate 81-DOF Poisson job.

## Recover from a clean LX checkout

No private v35 tar, Site ID, credentials, npm, or compiled build is needed. From the LX checkout root, use Python 3.12.16 with zlib 1.4 (the pinned runtime envelope), and clone the original meshio source. No third-party package installation is needed for the preflight.

```sh
set -eu
work=$(mktemp -d)
git clone --depth 1 --branch v5.3.5 https://github.com/nschloe/meshio.git "$work/meshio"
test "$(git -C "$work/meshio" rev-parse HEAD)" = b2ee99842e119901349fdeee06b5bf61e01f450a
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile meshio
python3 -IB docs/lx-offline/meshio-vtu/build.py "$work/meshio" "$work/project.zip"
python3 -IB docs/lx-offline/meshio-vtu/gate.py \
  --runtime "$work/runtime" --project-zip "$work/project.zip"
```

Expect a `preflight` receipt with `instances: 0`. It checks the exact ODE core pair and the **older meshio/v35 loader**, SHA-256 `d000e0e974afead7125cbe76add16d98d147260ebcd7d2fd5c8b19a30ee4dbe9`, recovered from the public v38 parts. The default v43 loader from the ODE recipe is not interchangeable. The gate checks the shim inventory, exact probe and oracle, and the mount ZIP built from 13 pinned upstream files (71,156 bytes, SHA-256 `642ef78794107a42eaf94ea9f44ebd1000ac608c19988feedd35d695e6a6dcb7`).

The read-only preflight does not compile, instantiate, or run a guest. Confirm the saved result separately with the independent oracle:

```sh
cd docs/lx-offline/meshio-vtu
python3 -IB -c 'import json;print(json.load(open("terminal.json"))["stdout"],end="")' | python3 -IB oracle.py
```

To start a **separately approved fresh test**, first reconcile the existing job history and stop if any previous attempt is unresolved. Use Node v24.24.0 and append `--run --journal /path/to/new/durable/journal` to the gate command. The journal directory must not exist; a reservation or start without a terminal record blocks reuse. Do not choose another path to retry an unresolved job. Results go to the new directory, not the historical receipt. The gate still accepts the original pinned v35 tar as the positional input in place of `--runtime` for archival reference.

## Limits and changes

- One guest, exit 0, no stderr; 150,705,685 of 650,000,000 fuel. Recorded wall time was 2.188 s including Node startup, not a hosted latency estimate.
- Linear memory: 40 MiB initial, 96 MiB maximum, not a peak measurement. Output: 2,560 of 4,000 stdout bytes, 0 of 2,000 stderr bytes.
- [build.py](build.py) narrows format registration to VTU, defers Rich imports to the logging paths, and lets the original XML reader and writer accept memory streams. No replacement parser, codec, geometry or mesh calculation is used by the producer. Other formats, raw appended binary streams, paths needing Rich, and arbitrary inputs are unverified. Use the small reviewed binary examples, not untrusted XML.
- No distribution metadata is synthesized. Upstream reports `unknown` in the XML comment; the version comes from the commit and source checksums.
- [Start](started.json) SHA-256: `6e131f51467591229c2a5d0fe5ed6dc08ff03aa13b97051a07f9245b57950c10`. [Terminal](terminal.json) SHA-256: `c12ebf58f159fad016b1fbdf0360b2fbc27e0df606b29a13fa9d6593f562ed5d`.
