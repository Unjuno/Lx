# Stage SciPy stats on the verified 137-registration HiGHS/FFT profile

**Stage only, not linked or run.** The baseline is the exact recovered
profile for the already accepted
[HiGHS and FFT fixtures](https://github.com/Unjuno/Lx/tree/c6d51e9f04dfc941bccdabcb1bf5cd4424285cc5/sites/l1/offline-expansion/native-linprog).
It is not the older 133-registration diagnostic. Baseline raw metered
WASM SHA-256 `57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7`,
raw Python ZIP SHA-256
`0de7855f5eee7fd9ea4c7bdefccd970d0a3b60b53079126ffdcfaf61b81a752d`.

## What is staged

- The exact baseline WASM's static constructor call sequence and the
  archived generated C and registration manifest match **all 137
  qualified names in order**. Both HiGHS initializers, prior BGLU and
  duccFFT remain unchanged. The candidate adds **only nine genuine
  SciPy stats registrations**, for 146 total. Old registrations and
  original initializer bindings are unchanged, new names and init
  symbols are unique and do not collide with the pinned CPython
  builtins. Candidate C SHA-256
  `7ed6d27ebcba673218ec86ff64573768462befde1adf177775883340fa5101d2`.
- The staged Python ZIP is **18,577,324 B**, SHA-256
  `b4cb0875ee81b9d10a10eadd995f8ac07b613f2fa79b7a65f2882d80eb57f7ba`.
  Of 2,686 existing archive members, 2,685 are byte-identical. The only
  appended file is the curated optimize initializer; its original text
  is the exact prefix and its original lazy `linprog` handler remains
  the fallback. The new genuine `Bounds`, `LinearConstraint` and
  `milp` are lazy. FFT files, `OptimizeWarning` and previous linprog
  implementation remain unchanged. There are 74 new Python/data files,
  73 byte-exact from the pinned SciPy sdist, plus the known historical
  spatial entry. The three old overlapping HiGHS Python files were
  verified identical to their upstream source and left unchanged.
- Nine real stats static ar archives were verified for exact member
  identity and actual `PyInit` symbols. The original one-object
  `lib_levyst.a` thin dependency was staged with its matching object
  and relocation checked. Neither the original HiGHS libraries nor
  FFT archive was duplicated. This native delta is **2,716,599 B**.

## Reproduce the stage

```sh
python3 -I -S -B stage_on_verified_highs_fft.py \
  "$ARCHIVED_PREFLIGHT" "$RECOVERED_HIGHS_FFT_BYTES" "$ARCHIVED_RELEASE_BUILD" \
  native-inputs.json "$NEW_EMPTY_STAGE_PATH"
```

The recovered byte directory is the exact gzip pair and registration
manifest used by the original HiGHS/FFT acceptance. The release build
directory supplies the pinned original `inittab.c`; no build script is
run. This command only reads known archived inputs and writes a fresh
isolated stage.

**First unmet verification gate:** use the exact 137-profile relink
arguments, including the prior HiGHS/FFT archives, and the staged
nine-archive stats delta in an isolated whole-link gate. Then remeter
with the existing resource limits and verify the new executable's ABI
and static constructor order *before* any separate guest run. Prior API
tests are baseline evidence, not proof that the new unlinked candidate
works. No site, link, compiler, or guest ran in this stage.
