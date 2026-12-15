# Small named-byte inputs and outputs on L1 v68

`dispatch/l1_inline.py` prepares and verifies an explicit request on the existing
owner-only `runner_submit_site_wasi` tool. It is an offline adapter: it does
not submit, retry, install, or expose an execution service. The reviewed source
uses `lx_input(name)` and `lx_emit(name, data)`, with no other standard output.

```python
from dispatch.l1_inline import prepare

job = prepare(
    "my-unique-example-id",
    'signal = list(lx_input("signal"))\n'
    'weights = list(lx_input("weights"))\n'
    'products = [a*b for a,b in zip(signal, weights, strict=True)]\n'
    'lx_emit("dot", str(sum(products)).encode())\n'
    'lx_emit("terms", ",".join(map(str, products)).encode())',
    {"signal": bytes([1, 2, 3, 4]), "weights": bytes([2, 1, 0, 1])},
    {"dot": 16, "terms": 32},
)
```

Save the exact generated source and ordered output limits privately before making
one explicit submit with `job.arguments()`. Use a fresh ID only for a genuinely
new reviewed request; never change IDs to repeat a job whose stop is unknown.
Read the original request using `runner_request_receipt(**job.lookup())` and
use its job ID with `runner_result`. Pass both normalized tool results to
`job.collect(receipt, result)`. The expected data here is `b"8"` and
`b"2,2,0,4"`. Retain verified outputs privately while still available.

A two-input/two-output fixture passed on the current L1 v68 with 197 full
stdout bytes, both output digests intact, and the terminal
result retrieved again without executing another job. This does **not** provide
native named-file streaming or long-term archival. Inputs are embedded in the
16 KiB source, and output metadata plus base64 must fit in the 4,000-byte
stdout envelope. Do not embed secrets. The adapter checks request, source,
build, stop, intact capture, names and hashes before returning any bytes.
