# Bounded HiGHS C API jobs (source candidate)

This adds a **data-only** route for sparse LP/MILP models to the genuine HiGHS 1.12.0 WASI C API. It does not replace the [verified fixed freight experiment](../c-api-probe/) or the [existing SciPy LX job adapter](../lx-job/). The data bridge has passed two separate certified local WASI runs with immutable data input. This is not a Site deployment.

Use the same `lx.highs.sparse.v1` JSON, with up to 32 KiB source data, 64 rows, 64 columns, 512 nonzeros and coefficients/bounds within ±100,000. Input is **never code**. The provisional transport is exactly one bounded binary frame on standard input. There is no guest file path, repository access, shell, environment, network, externally supplied solver flag or generated program. The future LX host can convert an authorized immutable JSON dataset and supply the resulting frame to fd 0; the existing public LX MCP surface does not currently invoke this new path.

```sh
python3 -B model.py ../lx-job/freight-lp.json > freight.lxh
python3 -B model.py ../lx-job/freight-lp.json --stdout saved-stdout.json \
  --certificate ../lx-job/freight-lp.certificate.json
```

Output verification does not launch a solver. A reported optimum only becomes independently certified when the supplied certificate matches the original model bytes and the computed primal optimum. Without a certificate the verifier reports feasibility only. It will not certify infeasibility from a solver status alone. Certificates are the existing exact rational dual, Farkas, or bounded integer-cover format. This does not generate such proofs for arbitrary inputs.

For durable request IDs and restart-safe output recovery in a normal project directory, use [offline project jobs](PROJECT-JOBS.md). This is opt-in and offline only.

## Framing and confinement

- Frame: ASCII `LXH1`, three unsigned little-endian 32-bit values `n,m,nnz` plus reserved zero, 64 lowercase model-SHA characters, then `n` columns, `m` rows, and `nnz` nonzeros. A column is four little-endian signed 32-bit words `cost,lo,hi,integrality`; a row is a bound-presence bitmask and two signed bounds (zero placeholder for omitted sides); a nonzero is unsigned `col,row` plus signed value. Nonzeros are strictly increasing by `(col,row)`, every row must be nonempty, and no trailing data is allowed. Maximum frame size is 8,020 bytes.
- `model.py` uses the already reviewed JSON limits, hashes exact input bytes and canonicalizes CSC order. `solve_job.c` separately rejects malformed frames before constructing a solver, checks finite bounds, and uses the same one-thread genuine HiGHS with random seed zero and exact MIP gap request. It calls LP for continuous models and MILP for mixed/integer ones. Unsupported statuses and parse errors do not produce an accepted solution.
- `stdin.mjs` supplies only the fixed frame to fd 0, then EOF; all ranges are checked before advancing. It neither opens a file nor grants any new import. The final host dispatcher must bind the frame to the authenticated original JSON bytes and allow the same import set as the proven fixed guest. It must preserve the environment/file-open deny-only boundary, no inherited environment, no preopens, and unchanged memory/fuel/output limits. The offline transport is pinned; a hosted LX tool does not currently expose it.
- Before linking a candidate, retain exactly the same genuine archive/member and SDK pins, use the existing deny-only three wrappers, and apply the same 96 MiB memory cap and fail-closed import/metering gates. New C source and all compile/header inputs require their own identity checks; do not reuse the fixed-fixture object or its artifact hash. Each later guest needs its own durable start/terminal and must not be replayed when outcome is unknown.

## Evidence so far

Host-only tests accepted the archived LP/MILP solutions when mapped to the candidate's explicit result schema, checked all primal bounds/objective and independent optima `18457/21` and `898`, refused a falsified objective, and confirmed an independent exact infeasibility certificate with a separate one-variable model. The stdin test refuses bad descriptors and pointers without consuming input and enforces EOF and frame-size limits.

The two 2,856-byte frames have SHA-256 `e40d653fff1e96cb0a0faafd502ec6c42cb78386c41723577d26b06840cc7d81` (LP) and `b4693aecc3bbd50444c5d7d7ccd39bb26954a00714011978508955690c94d747` (MILP). These tests establish wire equivalence and certificate behavior, **not** that the new guest solves a user-supplied model.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 test_model.py
node test_stdin.mjs
```

## Static build and admission

[START](build-started.json), [terminal](build-terminal.json), [ABI](build-abi.json) are exact machine records. The one isolated retained-input build completed in 6.671 s with one CPU. The metered module is 7,705,461 bytes, SHA-256 `fa1cddafa25f2c610c376f142ad50513520e096dbc80972b6a4ec51720f49d28`. Raw and metered validation passed; private memory starts at 20 pages, max 1,536 (96 MiB), and the same 11 WASI function imports remain. Environment, file-open, socket and randomness imports are absent. The solver members and deny-only object stay identical to the fixed experiment, and instrumentation covers 8,576 entries and 7,952 loops. The static admission step itself used zero guest instances.

The data-mode host below binds the canonical frame to the original dataset. This binary reads one whole frame and exits: LP and MILP therefore need separate admitted guest runs and journals. Test guest-side rejection of a malformed frame separately, not as evidence of a successful LP or MILP. The host must refuse invalid user JSON before any launch.

## Exact data runner preflight

`run_job.mjs` SHA-256 `ee9774e318beb1b8bcf2b1c6ac3809c0661657ad405a4c757bf4d5ed4a9c65ae` pins the admitted artifact and verifier sources. It captures the original bounded JSON and optional certificate, derives a canonical frame from those bytes, verifies the embedded data digest, copies the frame into isolated guest stdin and provides no paths, environment or preopens to the guest. The one-frame worker has 650M fuel ticks, a 20-second wall cap, 96 MiB declared memory, and 4,000/2,000-byte stdout/stderr caps. Only a separate execution mode creates a fresh journal. The verifier accepts a feasible uncertified result only as feasible; it never upgrades solver status into a proof.

Run the **zero-instance** checks from this directory:

```sh
node --wasm-max-mem-pages=1536 run_job.mjs CANDIDATE.wasm verify \
  ../lx-job/freight-lp.json ../lx-job/freight-lp.certificate.json
node --wasm-max-mem-pages=1536 run_job.mjs CANDIDATE.wasm verify \
  ../lx-job/freight-milp.json ../lx-job/freight-milp.certificate.json
node --wasm-max-mem-pages=1536 run_job.mjs CANDIDATE.wasm verify-negative \
  ../lx-job/freight-lp.json -
```

| Case | Source SHA-256 | Proof SHA-256 | Canonical frame SHA-256 | Independent bound |
| --- | --- | --- | --- | --- |
| LP | `bf813cecb6ff986bbde09c1dca383d654c22f13178fb79ba8bf34691519cf706` | `254e51da7f3485d16e4cf5b829e88b97848dab357c5ac1796826b952a54f4476` | `e40d653fff1e96cb0a0faafd502ec6c42cb78386c41723577d26b06840cc7d81` | `18457/21` (global rational dual) |
| MILP | `d43e958d413371ae0db8fd07f352dc1f41481d8209f273049a7b08cd03fc8f67` | `c8c244ad88516da8ad1cb439f6c3364e0a912d15e7f621ba27b29f3a16ec87bc` | `b4693aecc3bbd50444c5d7d7ccd39bb26954a00714011978508955690c94d747` | `898` (complete eight-mask rational cover) |

Both positive frames are 2,856 bytes. The fixed negative frame uses the exact LP data and sets its reserved word to 1 (SHA-256 `c8e6a53cab4269dc43430274a69e614458db853e0c219c55799aa93a88dea98d`). It tests guest-side frame rejection only. Invalid JSON or a proof bound to another model is refused by the host before creating a journal, and an existing journal is refused before starting a worker.

This exact preflight passed for all three frames; **no guest ran**. For separately authorized actual tests, replace `verify` by `run`, or `verify-negative` by `run-negative`, and pass a fresh journal directory as the last argument. Run these as distinct cases, never replay an unresolved journal.

## Executed data-job acceptance

Two serial offline guests used the exact LP and MILP frames above, one instance in each fresh durable journal. Both exited 0 with empty stderr and no timeout or trap. Independent proof, variable bounds, rows, integrality and objective consistency passed on each recovered output.

| Frame | Exact certified optimum | Time (worker + host verification) | Fuel ticks | Final guest linear memory | Stdout |
| --- | ---: | ---: | ---: | ---: | ---: |
| LP | 18457/21 | 391.029 ms | 142,684 | 2,162,688 B | 414 B |
| MILP | 898 | 516.241 ms | 3,220,996 | 2,752,512 B | 356 B |

[LP START](lp-started.json), [terminal](lp-terminal.json), [stdout](lp-stdout.jsonl); [MILP START](milp-started.json), [terminal](milp-terminal.json), [stdout](milp-stdout.jsonl). Final linear memory is not host RSS. Fuel counts instrumented entries/loops, not hardware instructions. The malformed-frame guest refusal is recorded separately below. Neither this proof nor the fixed freight experiment implies general SciPy coverage, installation from a cold checkout, or deployment on ChatGPT Sites.

## Actual malformed-frame refusal

One separately admitted invalid-frame guest received the exact 2,856-byte LP frame with only the reserved word changed to 1. It exited **2**, emitted exactly [`invalid bounded sparse model`](invalid-stderr.txt), and produced **empty stdout** (no numerical result). The [start](invalid-started.json) and [terminal](invalid-terminal.json) are exact captured bytes. It used 27,434 fuel ticks in 268.499 ms, with 1,376,256 bytes of final linear memory, and no trap/timeout. The runner confirmed the process had stopped; neither positive job was replayed. This covers that exact malformed reserved field, not every malformed-frame possibility.
