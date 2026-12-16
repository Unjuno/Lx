# Fit sensor calibrations from two XLSX files in LX

[probe.py](probe.py) reads two small **real, data-only XLSX** workbooks with upstream openpyxl 3.1.5: one with inline strings, another with shared strings. It pools included reference/reading pairs by sensor, computes a calibration line, writes a fresh workbook, then opens the resulting bytes in a separate read-only openpyxl reader. It returns a complete XLSX, not a CSV or an XML preview.

The synthetic inputs are independent of openpyxl ([fixture generator](fixtures.py)). They contain 14 example readings, 12 included and two explicitly excluded by native Boolean cells, not strings or numeric substitutes. Neither workbook has formulas. For each sensor, the fit is ordinary least squares, `reading = intercept + slope × reference`. Residual variance uses `SSE/(n−2)`.

| Sensor | n | Intercept | Slope | Residual variance | R² |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 6 | 1 | 2 | 3 | 35/41 ≈ 0.85365854 |
| B | 6 | −3 | 0.5 | 0.375 | 35/47 ≈ 0.74468085 |

The output retains the old Linux [openpyxl probe's A1/B1 convention](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/library-compat/verify_native_release.py): text `LX` and numeric `42`. This is not a copy of the old workbook. The output contains 22 populated cells: 12 numeric and 10 text.

## Test scope

Only plain one-sheet workbooks named `Measurements`, with columns `sensor, reference, reading, include`. One or two workbooks, at most 128 records each, up to eight included ASCII sensor IDs, finite numeric inputs and at least three varying observations per fitted group. The assay rejects formula cells, external relationships, false numeric/Boolean coercion and degenerate fits. This is a reviewed fixture reader, not an untrusted Office-upload service. It does not handle charts, macros, formula recalculation, dates, arbitrary worksheets, other file formats or native Excel interaction.

Source modules remain unchanged. LX's `MemoryExcelWriter` uses genuine openpyxl `Workbook`, upstream `ExcelWriter` and `WorksheetWriter`, and uses `BytesIO` instead of the plain worksheet writer's temporary file. XML is serialized with upstream et_xmlfile (not lxml); the public `Workbook.save` filesystem route is not exercised. Actual output bytes are carried losslessly with a preset DEFLATE dictionary, the [MIT-licensed](LICENSE-openpyxl.txt) default openpyxl theme. The dictionary is pinned separately and contains no calibration data.

## Independent evidence

[oracle.py](oracle.py) uses the standard library only: it checks ZIP CRCs, workbook/worksheet parts and OOXML cell types; derives answers via exact rational normal equations; and compares every stored value and its type. [Host cases](host-checks.json) cover 16 additional sheets, 536 readings, 40 independently verified calibrations and 11 data refusals. [Negative controls](mutation_check.py) also reject 22 altered envelopes or cells even when recompressed and rehashed. These extra cases were not executed as separate WASI jobs.

### Recorded offline WASI run

[Started](receipts/started.json) → [terminal](receipts/terminal.json), one instance. Exit 0, empty stderr, **247,211,969 / 650,000,000 fuel**, wall time **2.914155 s** including Node startup. The 96 MiB linear memory cap and 40 MiB initial size are not peak-memory measurements. Stdout was **3,214 bytes**, byte-identical to [host.json](host.json); its lossless envelope contains the **18,448-byte XLSX**. No named-file write was needed in the separate host test with write attempts explicitly rejected.

```text
SHA-256
started  967998727129095b7915da38162df8eb85e26ff1fa53f0da3a8be02f4f9eb77c
terminal f51634f02594a69c04c33643f556643a2e70a686e9448f4eee5e261759e5a716
stdout   5a4f110a3832605ad6b6805be274ab046383185cbd87bab7bad8ed519f17bff6
XLSX     0c0ac9e8abb19b796d59de4624bcfa3e971e25019bca6b4fbfad5d496d7dd395
```

Recover the actual guest workbook with Python, **without** openpyxl, another guest, or access to Sites. Run from this directory and supply a new output path:

```sh
python3 -IB - ./calibration.xlsx <<'PY'
from hashlib import sha256
import json, runpy, sys
from pathlib import Path
p = Path("receipts/terminal.json").read_bytes()
assert sha256(p).hexdigest() == "f51634f02594a69c04c33643f556643a2e70a686e9448f4eee5e261759e5a716"
result = json.loads(p)
assert result["verified"] and result["instances"] == 1
assert sha256(Path("receipts/started.json").read_bytes()).hexdigest() == result["started_sha256"]
assert result["stdout"].encode() == Path("host.json").read_bytes()
proof = runpy.run_path("oracle.py")
data = json.loads(result["stdout"])
assert proof["verify"](data) == result["oracle"]
raw, cells = proof["recover"](data)
with Path(sys.argv[1]).open("xb") as f:
    f.write(raw)
print(len(raw), len(cells), sha256(raw).hexdigest())
PY
```

The saved bytes were reopened in openpyxl and decoded independently. A separate optional LibreOffice check did not complete, so there is **no native-application compatibility claim**.

## Rebuild and check (no guest by default)

The measured package archives were made with Python 3.12.16 and zlib 1.4, from installed original release files whose **193 Python files and four license/author notices** were verified against their distribution RECORD SHA-256 values. The two data-only XLSX fixtures are generated independently and included in the dependency ZIP. No package was rewritten or installed into the guest.

Public PyPI publishes the exact source-wheel hashes: [openpyxl 3.1.5](https://pypi.org/project/openpyxl/3.1.5/#openpyxl-3.1.5-py2.py3-none-any.whl) and [et_xmlfile 2.0.0](https://pypi.org/project/et-xmlfile/2.0.0/#et_xmlfile-2.0.0-py3-none-any.whl). `build.py` also accepts these wheels, checks their full SHA-256 and then verifies each copied member against RECORD. **The original measurements use the installed distribution route; the wheel-based rebuild is not claimed to have run.** The gate will reject any different resulting ZIP even if version numbers match.

```sh
set -eu
repo="$PWD"
task="$repo/docs/lx-offline/openpyxl-calibration"
work=$(mktemp -d)
python3 -IB docs/lx-offline/scipy-ode-bdf/recover_v38.py . "$work/runtime" --profile meshio
cd "$work"
python3 -m pip download --no-deps --only-binary=:all: openpyxl==3.1.5 et_xmlfile==2.0.0
python3 -IB "$task/build.py" --openpyxl openpyxl-3.1.5-py2.py3-none-any.whl --et-xmlfile et_xmlfile-2.0.0-py3-none-any.whl
python3 -IB "$task/gate.py" --runtime runtime --project-zip project.zip --dependencies-zip dependencies.zip
```

If you already have both exact releases installed, substitute `python3 -IB "$task/build.py" --local-verified-record` for the download/build commands. Use a new work directory if comparing both modes. Expected: project.zip 240,082 bytes (SHA-256 `a9a1d466598c86129bfea31673bcdcfac14cdc48af336c6d4d4d8d471b80c5a8`); dependencies.zip 18,408 bytes (SHA-256 `6a1b24f8f32057e10633bc2bc03bd7ff181f437b5dcbb244318a09453e8d264d`). Successful admission shows `instances: 0`, not a calculation. The public v38 reconstruction is separate from the exact v35 route used for the recorded measurement.

```sh
PYTHONPATH=project.zip:dependencies.zip python3 -BP "$task/probe.py" | python3 -IB "$task/oracle.py"
PYTHONPATH=project.zip:dependencies.zip python3 -BP "$task/host_checks.py"
```

No Sites deployment or package-wide compatibility is claimed. A separate newly authorized run requires Node v24.24.0 and `--run --journal /new/durable/directory`. Never retry an unresolved start under a different path.
