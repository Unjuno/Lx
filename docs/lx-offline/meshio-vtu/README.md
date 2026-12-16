# meshio 5.3.5 · compressed VTU, offline WASI

[One recorded guest](terminal.json) imported the real `meshio` package, created `meshio.Mesh` objects, called `meshio.write` and `meshio.read`, and summed the recovered nodal temperatures. This is a **VTU-only source build**, not the PyPI wheel, all meshio formats, a Linux execution service, or a Sites deployment.

| Case | Geometry | Recovered fields | Independent verification |
| --- | --- | --- | --- |
| [Original engineering-v1 triangle](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py) | 3 vertices, 1 triangle | temperature `[1, 2, 3]`, sum 6 | 5 binary arrays |
| Extended example | 4 vertices, 2 triangles | temperature `[1, -2, 3.5, 4]`, sum 6.5; cell pressures `[8, 13]` | 6 binary arrays |

The first case uses the original data and operations but a text stream instead of a writable temporary path. [The oracle](oracle.py) decodes the inline binary VTU independently with the standard library (XML, base64, zlib and struct). It checks 45 scalars, including connectivity, offsets, triangle types, coordinates and fields, and separately checks the package readback. The host and WASI both passed. VTU type IDs were Int64 on the host and Int32 on WASI; the integer values matched. This is semantic, not byte-for-byte file parity. This receipt does **not** cover the separate 81-DOF Poisson job.

## Use and reproduce

1. Obtain [upstream meshio v5.3.5](https://github.com/nschloe/meshio/tree/b2ee99842e119901349fdeee06b5bf61e01f450a). With Python 3.12, run from this directory:

   ```sh
   python3 -IB build.py /path/to/meshio project.zip
   PYTHONPATH=project.zip python3 -B probe.py | python3 -IB oracle.py
   ```

   The host probe used NumPy 2.3.5. The builder checks SHA-256 for all 13 input files, including the [MIT license](LICENSE.meshio.txt). Two fresh builds were identical: 71,156 bytes; SHA-256 `642ef78794107a42eaf94ea9f44ebd1000ac608c19988feedd35d695e6a6dcb7`. Mount this ZIP as a read-only LX project, add `/work/project.zip` to `sys.path` and use Python `StringIO` with `file_format="vtu"`, as in [probe.py](probe.py).

2. Check the recorded guest output without starting a job:

   ```sh
   python3 -IB -c 'import json;print(json.load(open("terminal.json"))["stdout"],end="")' | python3 -IB oracle.py
   ```

3. [gate.py](gate.py) requires the separately archived v35 ODE tar. The binary runtime and project ZIP are not committed. Default invocation only checks admission: `python3 -IB gate.py /path/to/l1-v35-scipy-ode.tar`. The recorded pair is a metered CPython 3.15.2 WASM (`fc6351db…`) and standard-library ZIP (`ecb7536b…`), with the original v35 loader (`d000e0e9…`). Full digests are in [started.json](started.json). Only a separately authorized new job may use `--run` (Node 24, fresh journal directory with the same scripts and ZIP). The runner refuses an existing start or terminal. Never clear or evade a journal to repeat an unresolved attempt.

## Limits and changes

- One guest, exit 0, no stderr; 150,705,685 of 650,000,000 fuel. Recorded wall time was 2.188 s including Node startup, not a hosted latency estimate.
- Linear memory: 40 MiB initial, 96 MiB maximum, not a peak measurement. Output: 2,560 of 4,000 stdout bytes, 0 of 2,000 stderr bytes.
- [build.py](build.py) narrows format registration to VTU, defers Rich imports to the logging paths, and lets the original XML reader and writer accept memory streams. No replacement parser, codec, geometry or mesh calculation is used by the producer. Other formats, raw appended binary streams, paths needing Rich, and arbitrary inputs are unverified. Use the small reviewed binary examples, not untrusted XML.
- No distribution metadata is synthesized. Upstream reports `unknown` in the XML comment; the version comes from the commit and source checksums.
- [Start](started.json) SHA-256: `6e131f51467591229c2a5d0fe5ed6dc08ff03aa13b97051a07f9245b57950c10`. [Terminal](terminal.json) SHA-256: `c12ebf58f159fad016b1fbdf0360b2fbc27e0df606b29a13fa9d6593f562ed5d`.
