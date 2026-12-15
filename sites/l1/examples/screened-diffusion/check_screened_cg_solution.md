# Reuse a saved screened-diffusion solution without solving it again

This offline, standard-library checker consumes the **exact** original grid
and RHS and the full retained named `solution` artifact described in
[the solve contract](screened_cg_rhs.md). It does not import the solver,
connect to Sites, recompute CG, write to the supplied files, or export or
re-register any artifact. A PASS means the authentic retained bytes solve
this fixed zero-Dirichlet grid equation within the declared tolerance; it
does not certify how a job reached a terminal state or that any other
operator or data set uses the same equation.

1. Read the issuing job's existing receipt by its original request ID.
   Require a known matching source SHA, issuing build, immutable named
   input references, and observed successful terminal stop. Also retain
   the named `solution` metadata. Reconcile its SHA and byte count with the
   untruncated solver result before accepting it. Do not fabricate
   expected hashes by hashing the three stage files to be checked.
2. From those existing immutable input references and result metadata,
   obtain the *trusted* `GRID_SHA`, `RHS_SHA`, and `SOLUTION_SHA`. Read the
   full saved bytes using the authorized read-only tools. Store each
   artifact in a separate local file, preserving its original bytes
   (including JSON whitespace; do not pretty-print or reserialize).
3. Run:

   ```sh
   python3 -B sites/l1/examples/screened-diffusion/check_screened_cg_solution.py \
     --grid grid.bin --grid-sha256 "$GRID_SHA" \
     --rhs rhs.bin --rhs-sha256 "$RHS_SHA" \
     --solution solution.bin --solution-sha256 "$SOLUTION_SHA"
   ```

   Exit 0 emits one manifest JSON line with independently computed
   relative residual, shape, size, and the three verified hashes. Exit 1
   refuses the evidence or the numerical result, with no success JSON;
   exit 2 is invalid invocation. Return the original immutable solution
   reference for subsequent analysis only after a pass. Missing evidence
   or an ambiguous stop is **not** grounds to submit a fresh job: keep
   the old receipt, verify by read-only lookup, and leave reuse pending.

The checker enforces the existing 512-byte grid header, dimension range
8–128 per side and maximum 9,216 cells, exact little-endian binary64
lengths, finite values, and a nonzero RHS scale from 1e-100 through 1e100.
It independently applies `x + 3 Σ(x − neighbor)` cellwise, treating all
four exterior faces as zero. Summing the squares with `math.fsum` checks
`||Ax−b||₂ / ||b||₂ ≤ 1e−9`; zero RHS requires an exactly zero numerical
solution. There is no iterative solve, dense matrix, or dependence on the
solver's residual report. The work and data storage scale linearly with
grid cells; this is not a measurement of hosted fuel or memory.

Verified local readback of the prior v70 named 32×32 run, without creating
a new job: original grid SHA prefix `f349d7f0`, RHS `36cbc259`, retained
8,192-byte solution `b4c49edc`. The independent residual was
`4.089217014772012e−10`, close to the issuing solver's
`4.0892169773e−10` with different operation ordering. The tests also
verify asymmetric grid faces, hashes and outer/inner metadata binding,
oversize or truncated artifacts, and numerical rejection even when
altered solution bytes are supplied with the corresponding new digest.

```sh
OPENBLAS_NUM_THREADS=1 python3 -B -m unittest discover \
  -s sites/l1/examples/screened-diffusion -v
```
