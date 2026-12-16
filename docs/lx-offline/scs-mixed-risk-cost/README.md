Fixed authentic SCS sparse mixed risk-cost allocation. Source-only; no build/run. Allocate shared units a+b=2 with cap a<=1, second-order risk radius r>=sqrt((3a)^2+(4b)^2), exponential cost t>=exp(a-1), minimize r+t. Unlike independent smoke tests, both cones share a and the budget couples a,b; the upper cap is binding. Genuine SCS direct C `ScsCone` z/l/q/ep path, sparse 8x4 CSC, no approximation or alternate solver. No user input.

Exact x=(t,r,a,b)=(1,5,1,1); primal slack s=(0,0,5,3,4,0,1,1); signed y=(-16/5,2/5,1,-3/5,-4/5,-1,-1,1); primal and dual objective 6. The equality dual is unrestricted; cap dual 2/5>0; both cone duals independently satisfy their cones. A^T y+c=0, b^T y=-6 and s^T y=0. With the binding cap and exact equality, strict positivity of the cap dual ensures the unique allocation a=b=1; objectives require the minimal t,r. The verifier independently stores a dense row-major matrix, not the guest wrapper's sparse CSC, and checks domains for both cones, equality, orthant cap sign, complementarity, objective/gap and fixed exact reference. Exp uses rigorous bounded Taylor intervals, SOC exact squares. Limits apply to approximate returned decimal values.

Rebuild original SCS direct archive SHA `d299ebacc9fc8a7d3a5c7d509fa2b2823d496bae10b0767968b24570eb0bb1e8` from [verified baseline instructions](https://github.com/Unjuno/Lx/blob/04bb84d1023e234de96fad14b1d203a07900d9b4/docs/lx-offline/scs-soc-audit/README.md); link only this wrapper with exact fixed-profile gates: six existing Preview 1 imports only, no stdin or preopens, <=128KiB module, <=96MiB memory, 650M/20s/2KB guarded guest. No new capability required; actual imports still must be validated after allocated build. No Sites change.

```text
fixture/oracle 6d1409c7f89f03cd8188a73f0a05b07bc754f8285c165c7df711833c9f5bd5db 5765b8c641469a16623946e358627748d65acbb55f4cd71417dd97e21c870919
test_active_cap_analytic (__main__.Tests.test_active_cap_analytic) ... ok
test_exact (__main__.Tests.test_exact) ... ok
test_refuse (__main__.Tests.test_refuse) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.006s

OK

```

## Observed offline WASI result

The exact fixed SCS wrapper ran once (225 iterations, 239.708 ms, exit 0, empty stderr). The shared budget and active cap, signed primal/dual SOC and exponential-cone conditions, complementary slackness, and both objectives were independently checked. Both objectives agreed with the exact value 6, and the largest certified residual was about 4.32e−10 < 1e−6. [START](guest-01-start.json), [terminal](guest-01-terminal.json), and [stdout](guest-01-stdout.json). No arbitrary input or hosted compatibility is established.
