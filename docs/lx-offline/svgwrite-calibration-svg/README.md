# Offline LX: scientific calibration SVG with svgwrite

An ordinary LX job reads bounded ASCII calibration CSV and serializes a native vector graphic through genuine svgwrite 1.4.3. Signed residuals are plotted in millivolts against the instrument setting in percent, with supplied 95% interval half-widths. Named/indexed marks and typed metadata preserve original source order and percentage, bias, missing values and uncertainty. This is separate from Matplotlib raster output.

## Exact supported profile

- Required columns `id,setting_pct,bias_mv,u95_mv`, strict ASCII/LF and at most 8 distinct short uppercase sample identifiers. Setting integer 0–100%, bias ±40 mV and half-width 0–8 mV. A blank bias is retained in metadata but not plotted. Blank interval with known bias produces a white marker without an interval. Numeric zero and a known zero-width interval are valid. Intervals are supplied inputs, not statistically re-estimated here.
- The output is SVG 1.1 with `300 × 220` coordinate space, predictable integer error-bar coordinates, no scripts or external resources, and embedded `urn:lx:calibration:1` metadata. The envelope returns exact original SVG bytes as Base64; output beyond the ordinary 4,000-byte limit is refused before stdout. No arbitrary SVG path parsing or online hosting is claimed.
- `provenance.py` compares 32 archived source modules to independently installed svgwrite 1.4.3 exact bytes and wheel RECORD; this is not direct wheel regeneration. Existing remote runtime and capabilities are unchanged; when actually run on WASI the job asserts svgwrite loads from the pinned `python315.zip`, not a stand-in or project dependency. It does not use distribution metadata to import svgwrite.

## Reproduce

1. `python3 -B host_checks.py` runs 32 generated cases / 108 rows and 12 malformed-input refusals. `python3 -B pack.py project.zip` makes the ordinary project bundle using inert Base64 `source.txt`; `python3 -B -c 'from job import run;run("project.zip")'` gives the host reference.
2. Against the original bounded CSV, `python3 -IB oracle.py < result.json` independently parses XML, reconstructs the exact mark projection with Fraction and verifies metadata/geometry order and missing-vs-zero semantics. `native_render.py` additionally checks pixel centers of the same returned image using an external Inkscape renderer and Pillow, not svgwrite.
3. Restore the unchanged runtime using the [pandas observation profile](../pandas-utc-observation-csv/), verify its exact hashes against `preflight.json`, copy in the project, and run `python3 -B gate.py STAGING` for zero-instance admission. Existing benchmark limits: 96 MiB / 650M fuel / 4000 stdout bytes. Do not launch without exclusive fresh allocation and a durable start/terminal journal; never replay uncertainty.

## Observed offline run

One exact admitted ordinary guest passed (exit 0, no trap/stderr, 1.954128 s, 159,752,286 / 650,000,000 fuel under 96 MiB memory cap). The 2,025-byte SVG SHA-256 is `80f65fbeedd01fbe2bfa94caa496ae456fa09c1fc9fecb3374fc066c0843a9ce`, exact same as the host reference. Independent XML verified 6 metadata rows, 5 plotted samples / 4 intervals. External Inkscape 1.4 rendered the same returned bytes at 300×220 and gave exact expected point-center pixels, including the white marker when uncertainty was missing. Original linked START/terminal and exact same-guest XML/render readbacks are included. No PNG or other binary committed and no additional guest.
