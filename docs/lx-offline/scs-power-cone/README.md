Fixed genuine SCS 3.2.7 power-cone workload, source-only. Maximize weighted capacity t when the two factors are a=1 and b=16 with exponent alpha=1/4: `(a,b,t)` belongs to the power cone iff `a,b>=0` and `|t|^4 <= a*b^3`. This is the weighted geometric-mean primitive for constrained resource allocation, not a second-order or exponential cone substituted for the library implementation. The C wrapper selects the original SCS `ScsCone.p` path, with binary-exact alpha .25 and no new runtime capability.

Canonical optimization minimizes `-t`. Exact primal `(8,1,16)`, slack `(0,0,1,16,8)`, dual `(2,3/8,2,3/8,-1)`, primal and dual `-8`. The genuine dual cone separately requires the first components scaled by inverse exponents, i.e. check power membership `(4*u,4*v/3,w)`; omitting this scaling fails the host test. The independent checker recomputes primal rows, stationarity, complementarity, both objectives and their reference, and both fourth-power cone constraints in exact rational arithmetic from decimal output. The stored budgets use relative polynomial residual for each fourth-power constraint and absolute 1e-6 for the remaining metrics. Approximate output tolerated only within budget.

Reuse the [immutable genuine direct SCS archive build](https://github.com/Unjuno/Lx/blob/04bb84d1023e234de96fad14b1d203a07900d9b4/docs/lx-offline/scs-soc-audit/README.md), exact archive SHA `d299ebacc9fc8a7d3a5c7d509fa2b2823d496bae10b0767968b24570eb0bb1e8`; wrapper-only link with unchanged flags. Its existing cone code implements power projection. Fixed fixture cannot read stdin; original six Preview 1 imports / 128 KiB binary / 96 MiB memory / 650M instruction fuel / 20s wall / 2KB stream caps were retained for the separately observed build and guest below. No Sites changes.

```text
fixture/oracle 7700b2e9123dcf00d1d212dc7da952014fd06dc629f0ef2666a5d3bca10a3a7f eede3623639d75d93cd08d7844a5617fc1c9b188b0462202945895043d4a00a3
test_dual_scaling (__main__.Tests.test_dual_scaling) ... ok
test_exact (__main__.Tests.test_exact) ... ok
test_refuse (__main__.Tests.test_refuse) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.003s

OK

```

## Observed offline WASI result

The statically admitted fixed 84,701-byte WASM ran once (200 iterations, 218.255 ms, exit 0 and no stderr). Independent signed primal/dual and KKT checks agreed with exact capacity 8 and both exact minimization objectives −8. The largest verified residual was approximately 1.58e−9, below 1e−6. See [START](guest-01-start.json), [terminal](guest-01-terminal.json), and [stdout](guest-01-stdout.json). This does not establish any general power-cone input or hosted compatibility.
