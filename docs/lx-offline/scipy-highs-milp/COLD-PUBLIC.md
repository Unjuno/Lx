# Cold recovery of the compact SciPy/HiGHS profile

**Evidence:** the Python ZIP was reconstructed byte-for-byte from the public ODE donor and official SciPy source. The exact metered WASM was reproduced in one native relink on the retained workbench. The ZIP output write met ENOSPC after WASM validation; the exact ZIP was then regenerated on another filesystem without relinking. See [native start](native-rebuild-started.json), [native terminal](native-rebuild-terminal.json), and [ZIP continuation](native-zip-continuation.json). Both files passed the [fixed-charge sparse WASI test](sparse-transport/guest-receipt.json). A clean native workbench has still not been built from a fresh checkout. This is offline evidence, not a production or general SciPy claim.

## 1. Recover the Python side

Use the LX checkout containing [the publicly pinned v38 recovery](../scipy-ode-bdf/RECOVERY.md) from commit `2ba790b0ee7a5d9890b75092e748915b4606f599` or later with identical recovery bytes. Use the SciPy 1.18.1 sdist pinned in [public-downloads.json](public-downloads.json). The reference Python ZIP uses Python 3.12.16 with zlib 1.4, and the check rejects any byte difference. This stage builds no native code. Create the output parent directory first; never replace an existing ZIP.

```sh
cd "$LX/docs/lx-offline/scipy-highs-milp"
python3 -BI prepare_public_python.py \
  --public-checkout "$LX" --scipy-source-tar "$CACHE/scipy-1.18.1.tar.gz" \
  --write "$OUT/highs-stdlib.zip"
```

Expected: 15,134,095 bytes, SHA-256 `94cc47c737de59e47c282ef0dfd2e9670de01b0641a39cb283cf980c63b8b0ff`. The overlay adds only the five pinned official SciPy files. No Linux runtime is used by the guest.

## 2. Verify the public native inputs

Download the upstream archive and the 18 files named in [public-downloads.json](public-downloads.json) into a local cache. The known upstream archive was produced by GitHub's v0.1.7 tag endpoint; in addition to the archive SHA-256, the recovery script verifies the embedded commit `7fbabcec286837441dfa7a4ea160ee4bba7777b8`. No URLs are fetched by the build scripts. A differently packaged copy is not the pinned archive. The cold workbench preparation uses a Linux x86-64 **build** host with shell, GNU make, patch, tar, shasum and uv. The generated LX WASI module does not require Linux.

```sh
python3 -BI stage_cold_native.py \
  --upstream-tar "$CACHE/wasi-python-upstream.tgz" --downloads "$CACHE"
```

Without explicit `--compile-workbench`, this audits only. If the entire cache passes, use the next commands in a clean isolated build directory on a reviewed build host. They are separate, explicit stages; do not relax failed gates. The upstream CPython stage may run its ordinary build probes. It does not instantiate a HiGHS optimization guest.

```sh
python3 -BI stage_cold_native.py \
  --upstream-tar "$CACHE/wasi-python-upstream.tgz" --downloads "$CACHE" \
  --public-lx "$LX" --compile-workbench "$OUT/new-workbench"
python3 -BI rebuild_cold.py "$OUT/new-workbench" --cold-pins
# Only after the prior audit passes, link once to a new directory:
python3 -BI rebuild_cold.py "$OUT/new-workbench" --cold-pins \
  --rebuild "$OUT/new-native" --wat-parent "$SCRATCH"
```

Before linking, the recipe checks that the output and WAT directories are fresh and have space. The observed WAT files were 471,552,496 and 475,027,610 bytes. With separate filesystems, create `$SCRATCH` first with at least 1 GiB available and leave at least 256 MiB available for the result directory. On one filesystem, omit `--wat-parent` and provide at least 1.25 GiB available. The recipe verifies and saves the Python ZIP before starting the native link. These storage checks and the read-only native audit were reverified; the earlier exact rebuild used the original storage layout.

The native audit compares 315 path-stable input identities (312 original link inputs plus the two HiGHS bindings and vendored solver archive). Only DWARF/debug records and their relocations are excluded from the portable object identities. Thin-archive order, path, member non-debug code/data/linking/relocations are included. The separate exact checks still cover 201 headers, 15 SDK libraries, 176 HiGHS members, the duplicate-symbol policy, registry and tools. It does not silently bless a separately built ABI. The rebuild also requires exact stripped, optimized and final WASM hashes and the ODE donor's exact 42 WASI imports. The result must fit the original memory and byte limits.

Expected final WASM after all gates: 31,880,986 bytes, SHA-256 `7109a7980aa3450683b28132254628c9957e6d28a7665448d95e8204692a07b6`. If any input or output hash differs, report and preserve the stopped build; do not call that binary the historical profile. You can also audit a retained original workbench with `python3 -BI rebuild_cold.py /path/to/ml-wasi-preflight`. Without `--cold-pins`, this original-input mode requires the original raw object hashes and original log. The historical [link receipt](native-link-receipt.json) records the initial optimizer refusal; the [post-link receipt](native-post-link-receipt.json) records the validated continuation without relinking or launching a guest.

A successful build writes no guest execution receipt, deploys nothing, and must not be mistaken for the existing [two-case offline MILP test](guest-receipt.json).

The upstream CPython, NumPy, SciPy, Qhull and OpenBLAS sources come from the archives under their own licenses. The carried tooling is derived from the pinned wasi-python source; see its [Apache-2.0 license notice](UPSTREAM-LICENSE.txt).

## Fresh public-source stage, December 16

The complete [public download lock](public-downloads.json) passed **18/18**, and the 50 public v38 parts reproduced the exact ODE donor and HiGHS Python ZIP. The [fresh-stage start](cold-source-started.json) and [blocked terminal](cold-source-terminal.json) record one clean dependency build, not a final relink. CPython WASI, zlib, Qhull, OpenBLAS, and NumPy reached the SciPy configuration gate. Fresh OpenBLAS and zlib matched the retained archives byte-for-byte. The stage stopped after 1,040.418 s because SciPy's `f2py -v` required `SOURCE_DATE_EPOCH`; no native HiGHS link or optimization guest started.

The corrected recipe passes the pinned upstream `SOURCE_DATE_EPOCH=1767225600` and `PYTHONHASHSEED=0` to individual build steps, preserving the separate historical GetBuildInfo epoch. A version-only probe against the untouched staged tools succeeded with this change (`f2py 2.5.4`, exit 0). The revised full cold staging and native SHA-256 reproduction have **not** been rerun yet.
