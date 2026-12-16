# Original SymPy feedback-control teaching model

A fixed, synthetic teaching plant G(s)=2/((s+1)(s+3)) with negative
feedback uses original SymPy 1.14.0 TransferFunction, Feedback and inverse
Laplace transform. The only inputs are the two fixed rational gains. No
arbitrary formula evaluation, hardware connection, or general-package claim.

| Feedback gain | Poles | Final value | Exact unit-step response (t ≥ 0) |
| --- | --- | --- | --- |
| 1/2 | −2 (multiplicity 2) | 1/2 | 1/2 − (1/2+t)e^(−2t) |
| 1 | −2 ± i | 2/5 | (2/5)[1−e^(−2t)(cos t+2 sin t)] |

The independent Fraction oracle constructs the coefficients by algebra,
checks poles and initial derivatives, and identifies each step law
from the characteristic ODE and its initial data. Both full and
transformed ODE residuals are exactly zero.

The pinned existing v35 WASI/stdlib pair ran one ordinary local LX
project job, with a recorded physical stop, two identical read-only
recoveries, and no second claim. Exit 0, empty stderr, 301,594,939 of
650M fuel and an unchanged 96 MiB limit. The 646-byte saved stdout
matches the authentic host SymPy output byte-for-byte. This is not
hosted Sites validation and there is no new binary or deployment.

Rebuild the fixture ZIP with `python pack-project.py`. Verify the original
saved result without rerunning a guest:

```sh
python -c 'import json; print(json.load(open("journal/terminal.json"))["result"]["result"]["stdout"],end="")' > recovered.json
python oracle.py recovered.json
```

Runtime provenance is pinned in runtime-source-pins.json and project.mjs.
START: `9aa4d510e30950469471ac6d73391265fa486867c0cc44373449b331ca06d10c`.
Terminal: `6e13e43edd3e68f3e14a8ac2999d925042431c17e898a4412693473dd6114944`.
Stdout: `b37031ea151e46e01b49e8db1521a87f4418a3ae085a5353dbedd40a391eedac`.
