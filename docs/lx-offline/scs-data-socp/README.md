# Data-only SCS: offline sparse SOCP

Use this opt-in LX workflow for small **linear-objective** cone programs with equality rows, ordinary upper-bound rows, and one second-order cone. The archived fixed SCS case is documented independently in [the baseline](https://github.com/Unjuno/Lx/blob/04bb84d1023e234de96fad14b1d203a07900d9b4/docs/lx-offline/scs-soc-audit/README.md). Neither profile changes the Sites deployment.

## Agent contract

Use `schema="lx.scs.user-soc.v1"`; specify `n,z,l,q,rows,objective`. Build A row-wise as `A x + s = b` with rows ordered z equalities (s=0), l scalar nonnegativity/upper bounds (`s≥0`), followed by a single q-dimensional Lorentz cone (`s[0]≥||s[1:]||₂` within the cone slice). For a lower linear bound, negate the whole row including b. Set `rows` to objects `{"b":B,"columns":[...],"values":[...]}` with sorted distinct zero-based column indices, nonzero signed integer values, and a nonempty row. Integers only, |coefficient|≤64, ≤6 variables, z+l≤8, q within 3…5, ≤13 total rows, ≤36 nonzeros. No quadratic objective, additional SOCs, other cone types, or empty rows; an invalid or unsupported status is not a numeric success.

`data_soc.frame(raw_json_bytes)` returns a deterministic little-endian binary frame. It starts with magic `LXSCSU01`, uint32 n/z/l/q/nnz, then int32 b and c, uint32 row pointers and columns, and signed int32 values. Maximum 448 bytes. Authenticate the raw JSON and encoded frame separately. Hand only that finite frame and EOF to fd0; never pass a terminal or open a guest path. `run_data_soc.py` authorizes only the included [exact fixture](use_case.json), not arbitrary new JSON files. To prepare another instance, produce a new trusted JSON/frame identity pair and fresh approved START. Never replay an unresolved execution. All successful numeric output is one bounded JSON line with x, s, y, and primal and dual objectives; accept it only after independent certification.

## Reproduce the recorded proof

No guest is needed to verify [the captured output](guest-01-stdout.json):

```sh
cd docs/lx-offline/scs-data-socp
python3 -B test_data_soc.py
python3 -B -c 'from pathlib import Path; import json; from data_soc import certify; print(json.dumps(certify(Path("use_case.json").read_bytes(),Path("guest-01-stdout.json").read_bytes()), indent=2))'
```

The implemented verifier computes original (Ax+s-b), (A^Ty+c), primal zero/orthant/SOC and dual free/orthant/SOC domains, signed complementarity, and both objectives and gap using exact rational conversion of decimal output. Numeric feasibility is **within tolerance**, not an exact assertion about the rounded result. Here x≈(t,x,y)=(5,2,1), x+y=3, active x≤2 has positive multiplier 6/5, equality multiplier −12/5, cone multiplier (1,−3/5,−4/5). The exact primal and dual optima are both 5. In the actual guest, reported objectives were 4.9999999991217452 and 4.9999999999833618, max certification residual ≈1.471e−9 <1e−6, 150 iterations, 189.990 ms, exit 0, empty stderr.

- [Native START](native-01-start.json), [terminal](native-01-terminal.json), [guest preflight](GUEST-PREFLIGHT.md), [guest START](guest-01-start.json), [terminal](guest-01-terminal.json). Original output 360 bytes SHA-256 `48f9006596062bd9b86a3569d1aafa8cd9800adfeb968990d01a12e016495c90`.
- Recover verified SCS 3.2.7 archive `d299ebacc9fc8a7d3a5c7d509fa2b2823d496bae10b0767968b24570eb0bb1e8` with [baseline build sources](https://github.com/Unjuno/Lx/blob/04bb84d1023e234de96fad14b1d203a07900d9b4/docs/lx-offline/scs-soc-audit/BUILD-PREFLIGHT.md); compile and link only [the user wrapper](solve_data_soc.c) using native START's exact flags from that original source tree. Runtime artifact is 86,840 bytes SHA-256 `60ccb43d8ca608e04e53ac6579b5f3bd8e7e3974eebdadbb67df485b9a8f8414`. Seven exact WASI Preview 1 imports (baseline plus fd_read), 96 MiB max guest memory, 650M instruction fuel, 20s wall, two independent 2,000-byte output caps, no environment, network or preopens. This source-only PR contains no vendored binary.
