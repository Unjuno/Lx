Same authenticated SCS SOCP data, direct archive and capability surface. Only genuine `SCS_INFEASIBLE=-2` from both call and info yields `primal_infeasible`, with a dual Farkas witness and no primal/slack vector or objective. Other statuses and failed witnesses stay failures. The original solved path and strict validator are reused without numerical changes; the earlier true guest stdout was re-read from main and independently accepted by wrapper dispatch. The original feasible case was rechecked from its saved output; the new infeasible case was run separately once offline.

In the fixture, x=0 and −x≤−1 are inconsistent. The last three rows carry a genuine radius cone. Exact normalized y=(1,1,0,0,0) is feasible for the dual zero/orthant/SOC product, Aᵀy=0, bᵀy=−1. If a primal existed, 0≤yᵀs=bᵀy−xᵀAᵀy=−1. The checker requires both dual domains and normalized negativity within rational tolerances; no bogus or inaccurate status, extra primal fields or zero witness can pass.

```text
C/verifier/JSON/frame 59fd13189d2aebf342e5293589975668d47b14ad71d0313f5a0593dd60bf9f50 b1729b5e80a151a0697d340fdedde4a4723114a56985e6d5f5e9869942fc138f 0a8fde4c915b3226b8b15d18c3f25189079dbcaf9235af5d6ff56cbe69026584 92923e9a054348fb2c907ce7cb8cb66b9f94ac52fbf815a8eabcb99a21ca2842
test_exact_witness (__main__.Tests.test_exact_witness) ... ok
test_input_shape_unchanged (__main__.Tests.test_input_shape_unchanged) ... ok
test_original_feasible_output (__main__.Tests.test_original_feasible_output) ... ok
test_wrong_witnesses (__main__.Tests.test_wrong_witnesses) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.002s

OK

```

## Observed standalone WASI result

One authenticated 124-byte fixture ran in 340.882 ms and exited 0 with empty stderr. The exact saved output was 135 bytes (SHA-256 `a818c4731b72d6f73dbbade034f1e6aaa9ba247136c05f270d9af05903b06fd2`). The independent verifier found separation exactly −1 and stationarity residual 1.441e−13, with no primal result. See the [START](farkas-guest-01-start.json), [terminal](farkas-guest-01-terminal.json) and [stdout](farkas-guest-01-stdout.json). No hosted deployment or general solver parity is established.
