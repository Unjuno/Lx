# Resume a stiff ODE from an authenticated saved state

Run [the first input](start.json) using the [ordinary data-only project route](../integration-project/README.md) and this directory's project_tool.py. Save its authenticated accepted and terminal responses. Prepare once with a unique request ID for each segment and the [compact public ODE build](../scipy-ode-bdf/RECOVERY.md).

```sh
python3 -IB docs/lx-offline/stiff-restart/bridge.py next PREPARED_A ACCEPTED_A TERMINAL_A next.json 3.4 4.2 5.5 7.5
# Prepare next.json via project_tool.py; submit B once, then recover the same job.
python3 -IB docs/lx-offline/stiff-restart/bridge.py verify-pair PREPARED_A ACCEPTED_A TERMINAL_A PREPARED_B ACCEPTED_B TERMINAL_B
```

The bridge certifies A's saved job, builds B from its exact checkpoint, then verifies B's unchanged input bytes and checks its trajectory against an independent uninterrupted closed form. B starts at the saved physical time and state, not at the original initial condition. This is a numerical restart, not serialization of BDF's multistep history; no bit-identical solution is promised. Checkpoint hashes detect mismatches but do not authenticate arbitrary JSON without the original trusted job responses.

Host SciPy split vs uninterrupted maximum error: 8.08e−8. Host analytic checks also passed and a modified saved state with stale digest was rejected. Public first-project admission created zero instances; no hosted changes.

## Verified two-job continuation

The first real offline WASI project [saved its state at t=2.8](terminal-a.json). The second project used only that exact [saved checkpoint input](next.json) and [continued to t=7.5](terminal-b.json) without integrating from t=0. Both jobs were recovered twice by read-only ID lookup; A was not rerun.

The [guest-free pair verification](pair-verification.json) certifies both receipts, binds B to A's actual saved checkpoint and compares B against an uninterrupted analytic trajectory from the original initial state. Maximum absolute error was 7.74e−8. Separately, host split versus uninterrupted BDF differed by at most 8.08e−8. These are numerical, not bitwise, comparisons.

A used 438,262,163 fuel in 3.304 s; B used 435,042,950 fuel in 4.204 s, each under a 650M fuel and 96 MiB configured memory cap. No hosted Site was changed or tested.

For a third or later segment, use the [receipt-bound continuation contract](CONTINUATION.md). It derives the next checkpoint from the certified predecessor's returned trajectory endpoint, not from its consumed-checkpoint digest. The no-guest tests already prepare a third segment from B and refuse mismatched predecessor receipts. Only A→B has been run in WASI; a third guest, replay of B, and byte-identical continuation of BDF's internal solver history are not implied.
