# Optional expression, triangle and workbook libraries (offline)

This second add-on catalog reuses the ordinary read-only Project admission
and exact public v43 WASI ODE base. Existing default profiles and the first
add-on catalog are unchanged. Only the listed upstream wheels and member
bytes are accepted; no package installer is run.

- **pyparsing 3.3.2 (MIT):** actual precedence-aware parse trees for two
  expressions, evaluated independently as exact rationals. A malformed
  expression is refused. Optional diagram generation is not tested.
- **trianglesolver 1.2 (MIT):** variable SSS and SAS input, using the actual
  triangle solver with independent geometry checks and degenerate rejection.
- **XlsxWriter 3.3.5 (BSD-2-Clause):** create a real in-memory XLSX, then
  retain its complete worksheet and shared-strings XML for the fixed small
  example. Cells, formula and sum are checked independently. The entire XLSX
  file is not archived by this ordinary-project example.

`python3 -SIB pack_next.py NEW_OUTPUT --wheels EXACT_WHEEL_DIRECTORY`
produces the optional profiles from an existing fixed wheel cache. No
network activity is needed with this mode. Import the package from
`/work/project.zip`, the same read-only Project slot as the first catalog.

The fixed workloads use one genuine WASI execution and two separate reads
of the same saved local result per profile. These are additional libraries,
not earlier Linux-case passes, production performance guarantees,
or formal Sites deployments.
