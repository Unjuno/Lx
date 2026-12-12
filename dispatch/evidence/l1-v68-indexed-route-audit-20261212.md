# L1 v68: which route actually carries an 8 MiB+ upload?

Read-only audit of the live authenticated MCP capability manifest, build `a8db995fed08c4f0b9e81fa763e44b929080354c929ce404053160c78712caaf`, and the committed v64/v68 recovery specifications. No credentials read, created or sent, and no upload or repeat HTTP request.

| Path | Advertised size | Role |
| --- | ---: | --- |
| Direct MCP binary put | 262,144 B | Small Base64 argument |
| Segmented MCP upload | 1,048,576 B total; 65,536 B blocks | Small resumable Base64 |
| Raw authenticated HTTP | 8,388,608 B total; 1,048,576 B blocks | Binary request body, start/status/finish managed through MCP |
| Indexed authenticated HTTP | 268,435,456 B total; 4,194,304 B blocks | Automatically selected **above** 8,388,608 B by stream start; binary body remains HTTP, not MCP |
| Guest / binary range read | 262,144 B per range | Reading a slice is not transferring the full object into WASI memory |

**Decision:** The v68 contract does not provide an MCP-only body route for a single 8 MiB+ indexed dataset. A successful MCP reservation does not prove that the actual chunk endpoint is reachable. Use the existing documented owner-authenticated same-Site endpoint only after a supported client on that route proves reachability. Do not treat multiple small datasets as one content-addressed indexed dataset, copy credentials from a browser, follow redirects, or silently choose another host.

The [20,000-step compute check](l1-checkpoint-restart-20261212.json) is independent. The [indexed acceptance plan](../../recovery/performance/l1-v68-indexed-live-boundary-plan.md) tests exactly 8,388,625 B; it remains **unrun on the hosted body route**. The earlier unauthenticated status preflight timed out before any HTTP response (curl 28, HTTP 000): neither a confirmed authorization refusal nor proof the Site was down. No reservation or upload followed. A future reachable test must preserve the transfer ID across client restart, verify monotonic offsets, exact boundary/tail reads and the whole digest. Only then claim that size passed, not 256 MiB or GB sizes.

References: [v64 protocol](../../recovery/v64/README.md), [v68 restore and limits](../../recovery/v68/README.md), [official Sites help](https://help.openai.com/en/articles/20001339-creating-and-using-chatgpt-sites). The Sites help describes hosted tools and storage generally; it is not evidence of this application's ingress limit.
