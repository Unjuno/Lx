# Three additional source-first local LX examples

These fixed scientific examples use the existing v71 Project and named-result contract. This add-only path does not modify the stock runner, its caps, workflows, or the formal LX site.

| Example | What it does | Scope |
| --- | --- | --- |
| MessagePack 1.2.4 | Decodes a new two-channel binary sensor fixture, integrates irregular time steps by the trapezoid rule, and saves a binary energy summary. The two totals are 2.350 J and 1.845 J. | Existing pure Python fallback only; no native extension. This is not the old 31-byte telemetry result. |
| uncertainties 3.2.3 | Propagates a shared calibration error through two readings, their difference, and their mean. The covariance is nonzero, but the common component cancels from the difference. | Demonstrates the package already in the exact compact runtime. This is not a new bundled library. |
| opt_einsum 3.4.0 with NumPy 2.5.4 | Contracts four fixed integer calibration maps to a 2×2 result. The planner estimates 152 operations instead of 168 for left association, not a speed measurement. | An end-to-end use of packages already in the existing compact runtime; not a new bundled library. |

For MessagePack the tagged upstream Python and COPYING files match the five fixed Git blobs. The full Apache-2.0 text included in the tested Project is the separately pinned existing copy. The uncertainties runtime closure matches ten tracked Python files and the BSD notice. The package version module is build-generated; the tested copy and its published core metadata are pinned inside the existing compact archive, not represented as tag source. For the opt_einsum closure, 18 Python sources and the MIT notice match the official tag; core metadata matches the published PyPI pin. The runtime-generated version leaf differs from the tracked version source, and the retained WHEEL member is not source-verified. The NumPy backend is scoped to the exact existing runtime. No original wheel body was verified. No wheel download, obtained-from-installed-package substitution, or remote execution is implemented here.

## Offline Project preparation

Use Python 3.12.16 with the byte-compatible zlib 1.4 or an environment that proves the same ZIP output. Supply pre-admitted files at the fixed relative paths in cases.json. Use the existing pinned compact archive for the covariance and tensor-chain examples. The helper verifies raw material and built Project hashes, writes a new local directory, and never launches a job.

    python3 -IB stage.py msgpack-energy /absolute/private/materials /absolute/private/out-energy
    python3 -IB stage.py uncertainties-covariance /absolute/private/materials /absolute/private/out-covariance --compact /absolute/private/python315.zip
    python3 -IB stage.py tensor-chain /absolute/private/materials /absolute/private/out-tensor --compact /absolute/private/python315.zip

All three examples use one named input and one named output. Exact input, Project, expected output names, byte counts and SHA-256 hashes are in cases.json. Source entries and inputs in this directory are authored fixed examples; third-party source bodies, runtime images, raw results, and internal execution records are not distributed here.

## Evidence boundary

For each exact Project and input, one newly executed metered local v71 WASI job ended normally. The same locally persisted named output was read in two separate processes, and a non-author independently checked the numbers. The archival-clock test was simulated. Public runtime pin provenance applies to the two fixed local input byte streams, not to shared job IDs, storage, loader or production equivalence. CI and the formal Site were not used. This private candidate needs separate authorization before GitHub publication.
