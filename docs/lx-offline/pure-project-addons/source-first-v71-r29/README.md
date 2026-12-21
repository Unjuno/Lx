# Source-first named-output examples for local v71 WASI

These four fixed examples use the existing local Project and named-result contracts. This directory is an alternative to the wheel-based reproduction candidate, not an update to it. It does not change the stock runtime, intake limits, workflow, or existing documentation.

| Case | Retained result | Source-first change |
| --- | --- | --- |
| PyYAML 6.0.3 | Synthetic schedule: 740 and 990 W·min | Exact older Project and local result; no rerun |
| pycparser 3.0 | C declaration outline, no compilation or C execution | Remove WHEEL only; retain official published core METADATA used at runtime |
| python-dateutil 4.0.0 and tzdata 2026.6 | NY intervals 169 and 168 h; UTC 168 and 168 h | Remove four unused packaging metadata members. Generate a minimal dateutil version value from the fixed official 4.0.0 tag contract; this is not the wheel's generated module. Only the two exact tracked TZif resources are selected, not the full database. |
| xlrd 2.0.1 | Four typed cells from a synthetic BIFF2 file | Drop METADATA, WHEEL, and top_level.txt. Keep the original full license and existing one-location mmap import relocation for bytes-only input. |

Eight packaging files were dropped and one dateutil generated version member was replaced by an explicitly tagged local version definition. The input fixtures, authored guest programs, names, and expected output bytes are unchanged.

## Offline preparation

Supply local files already obtained and admitted from the fixed official source references and the single published PyPI core metadata pin. Put each source file under the relative material path recorded in cases.json. Those paths identify the original directory layout underneath each named material root; the script does not download anything, use an installed package as a substitute, extract a wheel, or install libraries. It verifies the exact raw SHA-256 and length of every selected file, preserves the license text, and refuses newly generated ZIPs unless they match the recorded candidate bytes. The earlier byte-compatible environment used Python 3.12.16/zlib 1.4; nothing here claims the version of each original compressor was separately stamped.

    python3 -IB stage.py pycparser-outline /absolute/private/materials /absolute/private/new-output

Case names: pyyaml-schedule, pycparser-outline, calendar-dst, xlrd-calibration. The output directory must not already exist. Only the tiny dateutil version module and the single reversible xlrd compatibility change are applied by the stage helper. The serialized admission plan is not submitted. Calendar's Project and xlrd's dependency require the existing local verified two-part P0 plan. Stock Project, dependency, and request size limits are not changed and no new source-transfer mechanism is introduced.

## Evidence and boundaries

The three changed candidates each ran exactly once on the retained metered v71 core and compact local Python archive under the constrained Node host. Each normal run saved its named result to local disk with both true stream measurements intact, the same saved bytes were read by two separate processes, and non-authors independently confirmed the original fixture's result. PyYAML uses the unchanged prior local proof. The cold archive branch used a simulated clock.

The archived result, job/attempt details and logs are not included. Public Optuna input-pin provenance applies only to the same two local runtime inputs, not to loader equivalence, a shared run, storage or the official Site. No original wheel equivalence is claimed. No definitive effective main protection, CI result or production outcome was established. This draft needs separate approval before any publication or deployment.
