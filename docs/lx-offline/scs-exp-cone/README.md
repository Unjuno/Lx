New fixed genuine exponential cone epigraph. Source-only, not a compiled result.

Minimize t, subject to a=b=1 and `(a,b,t)` in the exponential cone: b>0 and `b exp(a/b) <= t`. This is the primitive used in geometric programs/log-sum-exp, not another LP, QP or SOC surrogate. In SCS `A x + s = b` the first two rows fix a and b and the last three give slack `(a,b,t)` in a single `ScsCone.ep`. Exact minimum is exp(1). Primal slack `(0,0,1,1,e)` and dual `(-e,0,-e,0,1)` satisfy stationarity, both domains, complementarity and equal objectives. Dual interior-branch inequality for negative u is `(-u) exp(v/u-1) <= w`, verified separately. Decimal output is converted to exact rational; a 40-term exponential series with rigorous signed reciprocal and tail enclosures covers the bounded arguments. Exp(1) enclosure width under 1e-40 and measured solver residual budget required 1e-6. This tests one fixed cone only, not the entire SCS or CVXPY API.

Link only this wrapper against exact previously proven genuine SCS direct archive `d299ebacc9fc8a7d3a5c7d509fa2b2823d496bae10b0767968b24570eb0bb1e8` from [the pinned public SCS build](https://github.com/Unjuno/Lx/blob/04bb84d1023e234de96fad14b1d203a07900d9b4/docs/lx-offline/scs-soc-audit/README.md); its original exp_cone.c was already in the hash-checked archive. Reuse unchanged codegen/static caps and six prior allowed imports only; no new capability needed, fixed fixture has no stdin. Require actual separate static admission before guest. No native compile or guest performed here.

```text
fixture/oracle d0e4e27910753702720f9426e4c552e459511f9237c1e4c88e9f6e284bf938c1 6813f9b73e8717dce4c03d75da3e0b392eee1d7f991fb1229cf748cc0604794f
test_bounds (__main__.Tests.test_bounds) ... ok
test_positive (__main__.Tests.test_positive) ... ok
test_refusals (__main__.Tests.test_refusals) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.004s

OK

```

## Observed offline WASI result

The exact admitted direct SCS guest ran once (175 iterations, 199.689 ms), exited 0, and emitted no stderr. Computed primal and dual values were `2.7182818260111454` and `2.7182818277963690`; the independent rational certificate verified both exponential-cone domains and the reference optimum `exp(1)`, with maximum residual below `2.45e-9`. See [START](guest-01-start.json), [terminal](guest-01-terminal.json) and [stdout](guest-01-stdout.json). This is a fixed offline fixture, not general exponential-cone input or Hosted Sites compatibility.
