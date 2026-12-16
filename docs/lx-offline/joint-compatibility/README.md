# Check before pooling thermal sensor rates

This workflow retains each sensor's fit, then compares the shared-rate and separate-rate fits using the same physical rate bounds. Read `decision` first:

- `incompatible`: the likelihood-ratio screen rejects a shared rate at p < 0.05. No pooled rate or interval is returned.
- `inconclusive`: a fit is unresolved, an interval crosses the allowed search domain without reaching its endpoint, or a numerical check fails. No pooled rate or interval is returned.
- `not-rejected`: the screen did not detect a conflict. This is not proof the rates are equal.

The screen assumes independent Gaussian errors with known sigmas, interior fits and an adequate relaxation model. It is approximate, not a guarantee; the reported p-value is not the probability the rates are equal. Separate estimates can still be useful even when pooling fails.

Use the [joint input format](../joint-relaxation/README.md) and [normal project route](../integration-project/README.md):

```sh
python3 -IB docs/lx-offline/joint-compatibility/project_tool.py prepare INPUT.json NEW_DIRECTORY \
  --request-id UNIQUE_STABLE_ID --runtime-build VERIFIED_RUNTIME_BUILD
python3 -IB docs/lx-offline/joint-compatibility/project_tool.py certify NEW_DIRECTORY accepted.json result.json
```

Run `certify` after submitting once and recovering the same job. The certifier uses independent mpmath fits and closed-form chi-square tails; a failed independent fit cannot produce a certificate. [Host checks](host-reference.json) exercised all three decisions; the contradictory example retains rates 0.16, 0.42 and 0.90 with no pooled interval. [Offline admission](preflight.json) did not launch a guest or contact a hosted Site.

## Measured offline result

[One actual public WASI run](terminal.json) through the ordinary in-process LX worker retained separate rates near 0.16, 0.42, and 0.90 with separate profile intervals. It returned `incompatible`, Δχ² 262.96538, p ≈ 7.903e−58, and `pooled: null`. The independent checker agreed to maximum absolute error 2.15e−13. Two identical read-only lookups retrieved the same job, with no second guest.

The guest finished locally in 2.873 s using 337,403,352 of 650M fuel; 96 MiB was the configured memory cap, not a measured peak. The weak and compatible cases are host-only checks. Hosted Sites were not changed or tested.
