# LX on ChatGPT Sites — production v70 acceptance

2026-12-15 JST. The deployment and the compute checks below are separate observations. The existing owner-only Site was updated in place; no external runner, Linux service, audience change, or parallel Site is required. The UI identifies the product as LX and retains usage instructions and the read-only execution log. Retired Site navigation was removed.

- Sites v70 published 17:19:01 JST with MCP enabled. Live runtime SHA-256: `7ee6bae93b78e5ec4d94c942667564f0a4999235dc835d7adcc55ca6de77be84`. The deployed package contains 105 files (61,982,720 bytes in the platform-normalized tar).
- The v69 live NumPy smoke returned `9\n` in 2.559 s of guest execution. From v70 the same result and a v68 result were recovered with their original run/attempt identifiers and issuing runtime versions, without resubmitting either job. An independent v68 FEM readback preserved 316 bytes.
- v70 job A executed once (4.820 s), returning two immutable named outputs, 8,193 B and 33 B. The actual MCP result bytes were recovered in three ranges (8192 + 1 + 33 B). Full and range SHA-256 values were independently recomputed from the bytes.
- v70 job B executed once (2.092 s). It reused A’s two output datasets directly as its two named inputs, without uploading either result again. Observed `[8193,33,1036355,"4a7e082dfce0b24fcab189f53ba3c4f170715dd39ccda3947e6f8099f2f2296b"]` matched the independent reference.
- Both new receipts were recovered by their original input fingerprint on the read-only MCP path. The attempt IDs matched the results, stop was observed, exit was 0, and receipt recovery did not request dispatch. This does not claim a fault was induced in production.
- Request sources were 240 and 190 bytes, raw output cap 4 × 256 KiB (1 MiB combined), 8 KiB/read, Python source cap 16 KiB, guest linear memory 96 MiB, fuel cap 650M, one guest at a time, no guest network, shell, or runtime package installation. These are application limits rather than measurements of every workload.

## Not claimed

The named handoff and recovery checks above are real hosted tests. The separate optimization, clustering, explanation and numerical checkpoint suites referenced in this repository are local/CI evidence unless explicitly labeled hosted. This release does not establish arbitrary native packages, GPU execution, large models, multi-host scaling, physical Safari rendering, or support for non-authorized users.
