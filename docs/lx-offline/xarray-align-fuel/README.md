# Measuring the two-NetCDF xarray job's fuel

**The measured change saves 0.22% of guest fuel, not wall-clock time.** The genuine
Python/xarray stack dominates: 474.05 million of the 577.06 million fuel units
(82.2%) had been spent by the end of package imports, before reading the two input
envelopes. That includes 68.76M for Python and the ordinary LX wrapper/stdlib and
405.29M for the genuine package import chain.

Both ordinary job results were independently verified against native libnetcdf
and matched all 16 selected/union cells, their integer/null types, and every
missingness and conflict state. All three stdout byte streams match (903 bytes,
SHA `adc5d259043a38f21e5027797063cd52e1c7433ccbe08cd0966f65a56803f773`).

| Ordinary job variant | Fuel used, cap 650M | One host wall sample |
| --- | ---: | ---: |
| Original (exact published receipt) | 577,024,618 | 6.47 s |
| Reused validated file handles and index membership | 575,735,165 | 8.17 s |

Fuel saved: 1,289,453 units. The latter wall sample was slower. Both are single
measurements with Node and the original loader; they do not establish a wall-time
difference or Site performance. Headroom at this input/cap rose from 72.98M to
74.26M fuel, so this does not establish that larger files or jobs fit.

The original opened each file once for validation and again through xarray's
NetCDF reader. The optimized job passes the already validated handle into
xarray's upstream `H5NetCDFStore`, using the real xarray store/CF decoder and
`xr.align`. Two separate reindexes for dummy presence arrays become a Cartesian
membership check on original coordinate axes. Host Python profiling counted four
file opens before, two after. Host comparison likewise confirmed equal typed
outputs on 40 joins (1,210 union cells) and the same 19 rejection cases.
The private store interface is pinned to the documented xarray/h5netcdf versions.

## Where the fuel goes

One separate **profiling-only** guest emitted nine short milestones on stderr.
The pinned observational loader records the existing fuel global at the fd=2
call and delegates the same fd behavior. It grants no new capabilities, and
the production-comparable candidate used the original loader, not the observer.
The measured diagnostic overhead was 34,072 fuel units (+0.0059% vs original).
Some phases are composite; for example, the first load may include one-time
lazy backend setup, so it should not be interpreted as a pure file-I/O benchmark.

- Python/standard-library/project startup: 68.76M
- h5netcdf and transitive imports: 165.15M; subsequent explicit NumPy import: 211
- xarray and its transitive imports: 240.15M
- First/second file validation and load: 81.74M / 2.72M
- Envelope decode, alignment/typing, serialization: 0.13M / 1.64M / 0.007M
- Final output and interpreter shutdown: 16.77M

For a larger performance gain, test reusing one genuine package initialization
across multiple independent reconciliations **within one bounded LX job**.
That is a next experiment, not a measured improvement or persistent process claim.

## Reproduce offline

Use the unchanged fixtures, packer and oracle from the
[two-file alignment job](../xarray-align-netcdf-job/README.md) and the
prior pinned scientific stdlib, WASM, shim and ordinary wrapper. Each variant
folder has the exact code, gate, project manifest, admission and start/terminal
receipts; no libraries or large binary assets are added here. The profiling-only
folder also includes its exact instrumented loader; the optimized folder must
use the original loader (SHA `df1834a2…`).

1. Regenerate the source variants, if desired: in a disposable directory run
   `python3 prepare.py OLD_JOB.py ORIGINAL_LOADER.mjs OUTDIR`.
2. For each measured variant, pack its `job.py` with the previous job's
   `pack.py`, original left/right fixture files and request;
   put the result at `VARIANT_RUNTIME/project.zip`. Copy the exact fixture
   files/request and previous `oracle.py` next to the variant gate.
3. `python3 VARIANT/gate.py VARIANT_RUNTIME` runs only pin admission.
   A deliberate offline recreation uses `--run --journal FRESH_PATH`
   (Node v24.24.0; 40 MiB initial/96 MiB max memory; 650M fuel; exact same
   input and stdout/stderr caps). Never replay an unresolved start.
4. Recompute the comparison with
   `python3 compare.py ORIGINAL_TERMINAL TRACE_TERMINAL OPTIMIZED_TERMINAL`.
   Use the original terminal from the alignment job; the checker pins it.
   [comparison.json](comparison.json) holds the exact measured data.

Offline ordinary-wrapper verification only. No Site configuration or job
scopes were expanded.
