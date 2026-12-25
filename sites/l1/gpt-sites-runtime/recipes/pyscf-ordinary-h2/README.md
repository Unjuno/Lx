# PySCF 2.8.0 / libcint 6.1.1 ordinary H₂ WASIp1 recipe

This is a **host-side portable reconstruction and compile-only validator** for the existing LX WASM/GPT Sites route. It does not activate or modify the live Site material contract. The target is `wasm32-wasip1`, not a host Linux Python extension.

## What is pinned

- Official PySCF 2.8.0 and libcint 6.1.1 source commits, Git trees, compressed and expanded archives; ASE 3.25.0 wheel.
- 65 selected native source roles, including generated/derivative inputs explicitly required from the operator. The ordinary profile compiles 18 genuine libcint translation units without `WITH_F12`, 10 PySCF NP/GTO/VHF units, two bounded ctypes implementation units, one static address provider and one 147-entry CPython registry.
- 72 selected Python/basis runtime additions and four notices. This is a finite ordinary H₂ overlay, not an installation or complete PySCF/ASE distribution.
- Actual function D/U ABI shapes, CODE counts, the 27 typed CTS indirect trampoline shapes, the 147-entry registry DATA table and its ordered typed relocations. The fixed original script digests are recorded separately.

The earlier F12-ON configuration remains separate; the finite F12-OFF candidate does not replace the full libcint feature set. Neither unsupported AO2MO nor ECP functionality is silently fabricated. Exact private derivative files and generated headers are named by relative input roles and hashes in the recipe, **not included in this public repository**. Missing inputs are an explicit HOLD. Compiler toolchain identity is partially bound by the target libc / compiler-rt hashes and reported compiler version; the entire SDK distribution is not pinned here.

## Reproduce the finite profile

Use a local Python 3.10+ host. Supply the exact official archives from `recipe.json`, the listed private derivative inputs under one operator-controlled directory (relative names are in `native.json` and `data.json`), the flat CPython target header tree, and the selected WASI SDK. The script performs no download, package installation, link, or guest run.

```sh
cd sites/l1/gpt-sites-runtime/recipes/pyscf-ordinary-h2
python3 verify.py plan
python3 -m unittest discover -s . -p 'test_*.py'

python3 verify.py stage \
  --pyscf-archive /path/to/pyscf-2.8.0.tar.gz \
  --libcint-archive /path/to/libcint-6.1.1.tar.gz \
  --private-inputs /path/to/operator-inputs \
  --output /path/to/new-source-stage

# Optional selected runtime additions: add --stage-data --ase-wheel /path/to/ase-wheel.
# Not the base runtime tree; do not copy into a live Site.
python3 verify.py compile \
  --stage /path/to/new-source-stage \
  --sdk /path/to/wasi-sdk \
  --cp-headers /path/to/cpython-target-headers \
  --output /path/to/new-native-build

python3 verify.py verify-native --input /path/to/new-native-build

# Verify only an existing selected data overlay, without source archives or native tools.
python3 verify.py verify-data --layout stage --input /path/to/new-source-stage
# Alternatively, tree/usr/... and notices/... layout in a directory or a regular ZIP:
python3 verify.py verify-data --layout overlay --input /path/to/selected-overlay
python3 verify.py verify-data --layout overlay-zip --input /path/to/selected-overlay.zip
```

The compile executor uses the exact normalized compile-only arguments and a Linux x86_64 host with bounded child processes, local toolchain and network-denying seccomp. It checks material and CP header hashes before invoking Clang, then verifies real object ABI, dependency counts and exact selected source/CP-header dependency membership. The SDK include tree remains within the explicitly selected SDK root; full SDK header identity is not asserted. The finite check does not assert whole-object byte equivalence across compiler path changes. Outputs remain private in the explicitly provided host directory.

The selected-data verifier reads only the 76 named and pinned leaves, checks each SHA-256 and Git blob, rejects missing, duplicate and nonregular selected roles, and does not extract ZIP members or import Python packages. It does not assert unselected-file identity or a complete installation. The four notices are the historical selected data roles; PySCF’s fixed upstream `NOTICE` is separate and must be retained with applicable attribution for redistribution, alongside the full dependency licensing review.

## Recreate eleven exact source prerequisites

The optional `render_profile.py` entrypoint recreates eight fixed upstream source derivatives and three historical generated headers from a locally supplied, selected, exact PySCF/libcint source tree. It checks each original SHA-256 and Git blob, applies 43 ordered reversible byte-span substitutions, confirms the exact output identities and retains existing upstream opening license headers. It neither runs CMake nor claims a fresh configure result.

```sh
python3 -IB render_profile.py plan
python3 -IB render_profile.py render \
  --pyscf-root /path/to/exact-pyscf-source-tree \
  --libcint-root /path/to/exact-libcint-source-tree \
  --output /path/to/fresh-private-source-inputs
```

Use the exact fixed upstream source inputs identified in the lock and the existing recipe. The output is a fresh private directory containing the eleven named operator-input roles, exact license/notice copies, and a source-only change record. The other six private source prerequisites (CTS implementation/header, static provider, stock registry source and Python static loader) are **not** included or licensed by this source recipe and must still be supplied and independently verified. The CPython header/toolchain prerequisites are also separate. The existing `stage` command checks all required source and data identities.

The pure render function actually reproduced all eleven measured role byte sequences (196,660 original bytes to 201,486 target bytes) in an independently checked source-only run on the exact held stock/template inputs, including all 43 substitutions and seven preserved Apache opening headers. The source-only plan and deterministic fixture tests also passed. This is not a complete cold source-directory render, native build or original L18/L75 run.

See [source change record](PROFILE-CHANGES.md), [PySCF LICENSE](upstream-notices/PySCF-2.8.0/LICENSE), [PySCF NOTICE](upstream-notices/PySCF-2.8.0/NOTICE), and [libcint LICENSE](upstream-notices/libcint-6.1.1/LICENSE). These are exact fixed upstream public license/notice texts. Actual redistribution of modified source files and binaries still requires applicable prominent modification notices and all other dependency notices. No full upstream source, reconstructed source outputs or compiled artifacts are included here.

## Compare the two CTS record layouts

The optional read-only `verify_cts_layout.py` entrypoint checks the exact
owner-supplied CTS header (2,677 bytes, SHA-256
`d17e0c6145e699887ad303eee443413480c36ebf4a9541856884746c6387d144`) and a
supplied Clang AST record-layout dump. It verifies both struct sizes,
alignment, ordered member names, types and offsets, including the five-byte
`argument_kind` array. No header bytes or captured dump are distributed here.

Use the same WASI SDK 34 / clang-23 target profile as the compile-only recipe.
For example, with your own local values for `SDK` and `CTS_HEADER`:

```sh
"$SDK/bin/clang" --target=wasm32-wasip1 \
  --sysroot="$SDK/share/wasi-sysroot" --no-default-config \
  -std=c17 -O2 -fvisibility=hidden -fno-openmp \
  -I"$(dirname "$CTS_HEADER")" -fsyntax-only \
  -Xclang -fdump-record-layouts-complete -x c "$CTS_HEADER" > cts-layout.txt
python3 -IB verify_cts_layout.py --header "$CTS_HEADER" --layout-dump cts-layout.txt
```

The compiler command is syntax-only and emits no target object. The comparator
does not launch Clang, execute guest code, or write its inputs. A GO means that
the exact header pin and the two supplied layouts match the scoped expected
WASIp1 definitions; the dump digest is returned, but its provenance is not
authenticated by the comparator. The actual historical retained consumer
DWARF and a new syntax-only target compiler diagnostic on the exact same
header agreed in independently checked private evidence. This does not prove
new-object DWARF (not emitted), actual replacement, link, import or behavior.

## Acceptance boundary

Historical private runs independently verified compile-only native evidence for these candidate roles. The public validator and its deterministic synthetic tests are not scientific execution. A source or machine ABI GO is not a link, package import, runtime or original L18/L75 science PASS. Full fixed-base solver/archive closure, target linking, import-only checks, original scientific guest execution, notices/distribution review and live Site approval remain separate gates. Do not mark the formal ledger passed from this recipe or synthetic tests.

No raw native object, private derivative file, owner-library identifier, absolute historical workspace path, credential, or private runtime capture is included. Normal public input hashes and source identities are intentionally portable.
