# PyWavelets 1.8.0: one original 1D CI case, pending a genuine static link

[The old Linux source](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L15)
is exactly a 16-element float ramp passed to top-level wavedec and waverec
with db2 and periodization; it leaves level and relative tolerance at their
original defaults. guest_wavelet_cases.py keeps that condition and exports
the three coefficient arrays and all 16 reconstruction values for a
separate absolute-tolerance oracle. It does not run on a Linux host.

## What is, and is not, physically present

[GitHub run 50518563040](https://github.com/Unjuno/Lx/actions/runs/50518563040)
proved one relocatable _pywt.o (515,736 bytes,
d1b994af911288f53803d8052b2784444d6cc56ae9dd76cffc846768a9c52188) after
the target CPython/NumPy header hashes matched. The run publishes zero
artifacts; the indexed hash is not a physical linker input. The eight
official archive downloads in that run were 331,803,819 bytes. Its
header-only build did not produce the base CPython/NumPy link inputs.

The [312-entry baseline argument vector](https://github.com/Unjuno/Lx/blob/10e3626baec04f29a647710f78f2dac89e6c1bdd/docs/lx-offline/scipy-highs-milp/native_link_argv.json)
is public, not a distribution of the objects. Its actual split is:

| Input group | Count |
| --- | ---: |
| CPython relocatable objects: Programs, Modules, Parser, Objects, Python | 1 + 75 + 16 + 50 + 94 |
| CPython static archives: HACL and Expat | 6 + 1 |
| NumPy extension archives | 13 |
| SciPy extension archives | 42 |
| Other provider archives: NumPy, OpenBLAS, SciPy, two LAPACK shims, zlib | 4 + 1 + 6 + 2 + 1 |
| Total explicit baseline objects/archives | 312 |

A separate Modules/inittab.o slot and SDK libraries are not included in
312. Thin archive members must also be physically available and verified.
The public v59 recovery returns the already-linked WASM and library ZIP,
not any of these relocatable inputs. Neither header equality nor a
provider's finished WASM can authorize skipping the baseline input gate.
The recorded [public cold build](../../scipy-highs-milp/COLD-PUBLIC.md)
stopped after 1,040.418 seconds at SciPy f2py; a later f2py version probe
is not end-to-end baseline reproduction. The earlier header-only
check is superseded by the one expressly budgeted run below.

## Smallest one-run handoff, once the exact link inputs are available

1. Validate the real static workbench and [normalized recorded linker recipe](https://github.com/Unjuno/Lx/blob/4dc75da89dade6f1db636a8d52b55b6fcc14a08a/sites/l1/offline-expansion/continuous/cvxpy-osqp/link_python.py)
   using the baseline digest and the pinned WASI SDK34, CPython3.15.2,
   and NumPy2.5.4. Do not run a GitHub cold build with an unknown byte
   cap. No new build should start while the link-input gate is incomplete.
2. In one authorized public standard-runner job, compile the [four
   original Cython modules and five Meson C providers](https://github.com/PyWavelets/pywt/blob/v1.8.0/pywt/_extensions/meson.build#L47-L113)
   with the same verified headers. Both _pywt and _dwt/_cwt import each
   other's Cython interfaces, and the unmodified package imports _swt
   too. Do not prune those modules or replace the API with a C kernel.
   Reuse an exact saved _pywt.o only if a separately verified physical
   copy is found; if none is available, include it once in the combined
   job, not in another standalone measurement. Collect nine verified
   llvm-nm --extern-only --defined-only --format=posix transcripts for
   closure_plan.py; it is only a symbol gate.
3. Keep the baseline registrations, add the four fully qualified
   pywt._extensions.* initializers through the existing
   [dotted context generator](https://github.com/Unjuno/Lx/blob/df3cb1d633f064e043932a4b5db821711c343a8b/docs/lx-offline/scipy-highs-milp/gen_inittab_l1_subset.py),
   and link the five C providers as one archive. Use PyWavelets 1.8.0's
   original Python package, license and generated version/C99 settings.
   Re-meter the new link and check imports/exports, resource limits and
   runtime identity. Do not modify the fixed v59 loader pins to bless a
   different runtime. Once a new static candidate is independently
   verified, open it with the pinned compatible loader and genuine
   NumPy package and run this fixture exactly once.
4. Reuse [the existing archive-only
   readDiskArchive adapter](../../legacy-numpy-scipy-pandas/archive_smoke.mjs)
   and its [local-save/two-process pattern](../../science-ci/control-old-step/archived_control_ci.mjs).
   Persist the actual stopped guest's job, attempt, runtime, complete
   stdout and SHA once. Two fresh read-only processes must return the
   same identity and exact stdout bytes from the archive only, not
   dispatch or recreate an output. An independent reviewer evaluates
   the coefficients and reconstructed points from the saved stdout,
   not from running PyWavelets on the build host. This would be CI-disk
   readback, not hosted preservation.

The isolated changes do not modify any ordinary CI trigger or embed a
claim of a new guest before the authorized run supplies its evidence.

## Explicit cold CI gate

The separate `LX legacy PyWavelets 1D cold WASI (opt-in)` workflow runs only on the
matching label `lx-pywt-old1d-cold-ci` applied once to the reviewed same-repository
PR. Creation, synchronization, merge and a GitHub rerun do not start the
heavy job. This directory is also outside the existing ordinary readback
workflow's change paths. Apply the label once, only to the reviewed SHA.
Standard `ubuntu-24.04` only; 40 minutes and at most 550 MiB of additional
fixed build-archive bodies (21 inputs, 553,854,704 known-size bytes, leaving
22,862,096 bytes for the two source tarballs whose exact sizes are checked
on ingestion). This is the archive-body cap, not network traffic for the
ordinary sparse Git checkout of already committed project files. The
[official Linux x86-64 uv 0.13.15 wheel](https://pypi.org/project/uv/0.13.15/#files)
is included in the 550 MiB. No unpinned tool download, artifact upload,
credentials, Sites, or publication.

1. Admit the fixed public assets and resource bounds; the cold commands run
   in a network-isolated 8 GiB no-swap scope. The cold stage uses two CPU
   slots, with the remaining time after reserving reference-link and guest phases.
2. Use the exact corrected [cold source recipe](../../scipy-highs-milp/COLD-PUBLIC.md).
   Use the runner's existing CPython 3.12.16 and read its actual zlib version.
   The [exact historical v38 helper](https://github.com/Unjuno/Lx/blob/2ba790b0ee7a5d9890b75092e748915b4606f599/docs/lx-offline/scipy-ode-bdf/recover_v38.py)
   and 52 tracked recovery files are verified into one isolated view. Run
   that helper in the selected runner to check the historical raw ODE ZIP
   and its gzip envelope **before any fixed build-archive download**. Early
   overlay verification and the unchanged cold recipe use this same view;
   the shared recovery script and all reference output pins are unchanged.
   Rebuild the 312 original native link inputs plus the 3 reference additions;
   require the historical metered WASM and ZIP bytes. Any mismatch stops
   before PyWavelets. Do not substitute a different host zlib output or a
   different source tree. The acquisition below checks the renamed repo's
   transport without changing the historical raw-SHA entry point.
3. On the same workbench, compile the 4 official 1.8.0 Cython units and 5
   official C providers, add fully qualified inittab registrations, link
   once, and validate the reference imports, exports, memory and metering.
4. Run the original default-level 1D db2/periodization workload once. Save
   its stopped result, then use the local archive-only adapter in two fresh
   processes with the same job/attempt/build. Compare bytes and SHA to the
   stopped guest, and pass those saved bytes to the independent closed-form
   checker. Reject missing archive, mismatched attempt, and altered bytes
   only after the real positive case passes.

The CI disk archive and the diagnostic log are not a formal LX Sites
deployment or a persistent hosted archive; the actual typed link, WASI and
retrieval require a successful opt-in CI run. The previous single-object
`#202` receipt is not this proof. No 2D test is part of this workflow.

### Renamed upstream repository: one transport replacement

The published cold recipe's original tar pin and its CLI remain unchanged.
For this opt-in only, obtain the [same fixed upstream commit](https://github.com/ClayGendron/wasiverse/commit/7fbabcec286837441dfa7a4ea160ee4bba7777b8)
from the canonical `ClayGendron/wasiverse` archive endpoint (one request chain,
no fallback). The new tar occupies the single old source-tar budget slot.
The Qhull tar still needs its historical SHA; their aggregate allowance
remains 22,862,096 bytes. The ordinary sparse project checkout is separate.

Before the other archives, admit only the exact commit/root and recompute
the root Git tree `b3dfc6c778332600195d89d37017637e8c920551` from the archive's
4,569 leaf paths, Git modes and actual blob bytes, including both tracked
symlink texts. All 727 source directories and the 47,538,412 regular-file
bytes are covered. No extra paths, links to follow, or untracked empty
directories can enter the workbench. The receipt records the new tar's
actual bytes and SHA-256 as an envelope identity, not as the old tar SHA.

The offline cold consumer repeats that proof against the same received
tar and receipt, rechecks all 18 existing dependency pins, and supplies the
verified regular files/modes to the pinned original compiler function via
a local staging envelope (symlinks are verified only, never materialized).
Its staging SHA is reported separately. No build can count as accepted
unless both historical reference outputs are byte-identical before the
single PyWavelets guest. All these gates retain the existing maximum
budget and one authorized attempt; this approval ends Dec 20 2026 at
18:00 JST even if the CI time cap would allow a later end.
