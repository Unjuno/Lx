# HiGHS binding recovery after an interrupted build

The verified archived SciPy 1.18.1/WASI + HiGHS 1.12.0 profile remains the baseline (metered WASM `7109a7980aa3450683b28132254628c9957e6d28a7665448d95e8204692a07b6`, Python ZIP `94cc47c737de59e47c282ef0dfd2e9670de01b0641a39cb283cf980c63b8b0ff`). This note does not change those pins, release status, or hosted support.

## Observed attempts (2026-12-16 UTC)

- The first cold SciPy stage reached Meson but lacked `SOURCE_DATE_EPOCH` (terminal `54ee1bcdba79ffc37d1ee62911467ef53cd2979e2e723579455a70e2331128a9`). The corrected environment successfully configured and compiled part of SciPy before the 900-second guard (terminal `e9dbe1bd8267790b2e924483f6be9020398ec8f91ba36785551ef3a5fe51ef9f`).
- Original optimized flags, including `-O3`: an incremental two-worker build produced the native HiGHS thin archive, then `highs_bindings.cpp.o` was killed (exit 137; terminal `2b3f676019b3946907ea258b0914274f355b9b3ed139e86d431ab6555eb216db`). The single-worker exact-flag check hit the same outcome after 36.109 seconds (terminal `c7b3c325ef30f1ab100e6a47f3710864be325c42cd351a7d068433c6fb3f83a6`). System available memory fell from 2,008,096,768 to 1,291,595,776 bytes during that check; the sampler did not reliably capture compiler peak memory. OOM was not established.
- Separate `-O0` attempt **UNCERTAIN / do not replay**. Start observed at `03:39:17.033808Z`; 11 public/retained input identities checked, 600-second wall guard, 536,870,912-byte disk and memory floors, one logical CPU. Only argument 21 changed optimization; arguments 42/44/46 redirected the dependency target, dependency file and object. Observed dispatched argv SHA-256 `0f4665e44e9e0148af5d4483fdc9154093afd655b57bc090b77c386dd7a9c9cc` (includes local paths). The execution transport then disconnected and timed out during recovery. After reconnecting, the case journal, script and object could not be read back. No exit status, memory measurement, compiler artifact or terminal record was recovered. Do not resume/replay this attempt or infer either failure or success. No final LX link or solver guest was authorized or observed. The identifiers above are hashes read or emitted at the time, not downloadable copies of the missing journals.

## Narrow public-source path for future fresh candidates

Use the existing public staging instructions and deterministic f2py correction. Verify the pinned SciPy source tar, trimmed build cross-toolchain and original HiGHS archive. Archive hash alone does not pin referenced object contents for a thin archive: retain the original native input audit covering members, registries and ABI. Start from an independently authenticated configured graph, regenerate its required header by the original rule if absent, and pin the resulting graph before running the planner. Do not delete/reset a useful checkpoint or rebuild immutable prerequisites simply to change one binding.

From the repository directory, run:

```sh
python3 docs/lx-offline/scipy-highs-milp/plan_binding_probe.py \
  /path/to/configured/upstream-src /path/to/fresh-disk-output REVIEWED_GRAPH_SHA256
```

The planner prints the selected argv, comparison argv and environment to inspect. It **does not** execute a compiler, create files, or schedule a run. Review the graph separately; a hash copied from untrusted content is not a review. The single intended flag difference is `-O3` to `-O0` only for the pybind11 binding translation unit. Solver source, optimizer flags for all other objects, C++/WASI ABI, HiGHS thread policy and Python package content remain unchanged. Redirection affects only unused baseline output destinations. `-O0` avoids many optimization passes; it does not guarantee lower peak memory when templates dominate. No successful lower-memory compile is established.

For a separately approved new case, enforce one compiler, disk-backed temporary output, the resource guards, and externally durable start and terminal records. A missing terminal is not a pass and must not trigger automatic replay. Retain exact original raw object identity `2afaced258b5387f9cd6796854850b66ca228361806fe9c99573b427ef902721`; do not substitute a different object into the historical exact-build manifest or weaken its checks.

Before adopting any separately built variant, verify Wasm symbols and ABI, duplicate/import/size/memory gates and fuel ceilings. Then rerun independent numerical acceptance on the new candidate: original two-case MILP, fixed-charge sparse LP `18457/21` and MILP `898` with its independent eight-mask certificate, and the standard data-only job/recovery path. Include infeasible/invalid data and solver status checks. Numerical equivalence does not imply byte-identical artifacts. No hosted change or evidence is implied.

## Compact cold graph (planning only)

After pinned Meson configure, run `python3 compact_scipy_targets.py BUILD/scipy-build/targets.txt` next to the checked-in donor manifest. It produces a 46-target list: 42 original installed extension paths translated to their Ninja paths, both HiGHS bindings, and two additional compile roots (`_trlib`, `cython_optimize/_zeros`) needed to keep the original force-include checks. These latter two are build-only roots and do not expand the registry. The thin HiGHS solver archive is a dependency of the original binding target, not a reduced substitute. Pull the already reproducible Python ZIP from the A/B-pinned v38 donor plus the five-file public HiGHS overlay instead of requiring a full SciPy wheel installation.

Read-only `ninja -t graph` on the retained pinned configuration: all 46 targets resolve, compared with 97 original; 1,786 vs 2,617 dependency arcs and the same occurrence counts for every one of the 12 force-include source suffixes. This proves target resolution and graph coverage only; it is not a compile result, actual include check, or memory benchmark. Before attempting a compact build from a clean public checkout, finish a selective archive staging variant so that it validates the actual twelve include logs, retains the original LAPACK direct-call probe, and verifies the complete native inputs before a separately authorized link. Do not run the full install-plan copy on omitted targets or relax duplicate/ABI checks to make it pass. This selector addresses total work and storage; the binding compiler peak remains unresolved.
