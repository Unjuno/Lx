# Ordinary PySCF 2.8.0 / libcint 6.1.1: F12-OFF stock Wasm source profile

This companion describes the **ordinary** stock C profile for the fixed H2 RHF/ASE migration, not the separate F12-ON path and not the complete Python/runtime port. It is a source-preflight recipe. It neither invokes a compiler nor changes an existing checkout, creates a configuration, links a module, executes a guest, publishes a Site, or saves a result.

The source lock names 54 immutable public files from the pinned upstream PySCF and libcint commits, including LICENSE/NOTICE, exact Git blob IDs and measured SHA256/length. A separate exact upstream libcint CMakeLists pin documents the real F12 branch. The generated header profile is the deterministic stock template substitution for the measured target: no `WITH_F12` compile definition, no F12-only translation units or roots data; retain genuine `PTR_F12_ZETA` and all unrelated stock behavior. No assertion is made that OFF and ON objects are byte-equivalent.

## Read-only verifier

Use an operator-provided canonical absolute source directory with the selected public files arranged as `pyscf-repo/` and `libcint/`. These sources are not distributed by this recipe. The CMakeLists file is at `libcint/CMakeLists.txt`. An independently generated exact configuration can be provided in another absolute directory, with the three output header paths matching the profile. The verifier checks selected regular files with exact size, SHA256 and Git blob ID and verifies forward and inverse substitutions over the original templates. It does not generate or write a configuration.

```sh
python3 prepare_source.py profile
python3 prepare_source.py verify-source --source /absolute/operator-source
python3 prepare_source.py verify-config --source /absolute/operator-source --config /absolute/operator-config
python3 prepare_source.py plan --role cint/optimizer --stage M
python3 prepare_source.py plan --role pyscf/npdot --stage c
```

The plan command returns an inert JSON argv with `${SDK}`, `${SOURCE}`, `${CONFIG}`, and `${OUTPUT}` placeholders and an exact lexical dependency roster. It is **not** a build command invocation; controlling actual toolchain custody, resources, and target execution is a separate task. The compile profile is the measured WASIp1 clang target, explicit sysroot/resource-dir, `-O2 -DNDEBUG -std=gnu11 -fPIC`, stock role-specific includes, and libcint's stock `MIN_EXPCUTOFF=20` and `KEEP_GOING`. No OpenMP worker, F12, or host substitution is introduced.

## Evidence and limitations

All 28 selected ordinary stock C roles were separately compiled under the real F12-OFF profile and independently checked over the same current artifacts: 9 fresh batches, all compiler return codes 0, 1,207,433 object bytes, 760 exact dependency rows, 508 strong definitions, 252 undefined typed rows, 539 physical CODE functions, 74 DATA segments, 3,330 relocations, 180 GOT relocation observations, 52 warnings and 0 error markers. The current typed graph has 110 exact internal callable joins, no duplicate strong definition or same-name wire mismatch, and 142 residual rows across 38 names (139 referenced). The optimizer's two known F12-only symbols are genuinely absent; three retained reference counts decreased, and other stock candidate projections were measured, not assumed equal. The prior selected SDK structural owner proof supplies 75 typed candidate rows (24 names, including one DATA storage candidate, not an actual link). Remaining are linker-global/table synthesis relationships, four BLAS functions and six additional SDK callable targets. **No actual strict link, guest execution, or numerical/formal Site qualification is claimed.**

The existing ordinary H2 recipe and historical native ABI candidates are separate evidence, not current stock object or runtime equivalence. The owner-supplied registry/CTS bridge, compatible corrected CPython/NumPy/SciPy target build, genuine LP64 BLAS and generalized eigensolver/linear-solve providers, basis data, strict link, and original RHF/ASE numerical calculation/readback remain separate gates. Current partial or complete stock compile proof cannot establish a successful scientific guest, historical numerical parity, or formal L1/Site certification.

The source-preflight synthetic tests operate only on tiny temporary fixtures and the public profile. They verify path/size/SHA/Git/recipe validation and fail closed for mismatched input; they do not run scientific code.
