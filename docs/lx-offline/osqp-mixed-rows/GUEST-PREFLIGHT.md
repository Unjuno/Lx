Zero-instance preflight. Fixture SHA `714bfde127125af724fef9008142606f7136b3fb03c529ec422a1b70be0bea5d` maps to canonical 172-byte payload `e0b6dee84351d2b06a551e755937bcda95d9e42210de0207bf39b6f6d681af63`. The pinned equality/cap/floor endpoints map to row activities (4,0,3); signed dual (1,2,−3) with box multipliers zero; exact optimizer (1,2,1), primal and dual optimum −17/2. Same 650M fuel, 20 seconds, 96 MiB, 2,000-byte streams; fd0 is a private authenticated frame with EOF, no TTY, preopens, network or environment. No guest launched.

```text
mixed_qp da58589bab4704d7b1d4364d1c94555d2a429985543cfde49ead9a02270c47fc
run_mixed_qp 1be49157b6154af171f9ff44ef10552460acd410f8ff5acccd1c928363f691d8
PASS: identity, equality/cap/floor endpoints, pipe bytes+EOF, both output caps, timeout, exact certificate
{"sha":"d62eb2b98147904fa1b1718d576be45c2edd592efd7543202d01f274cf27c695","bytes":77460,"imports":["clock_time_get","fd_close","fd_fdstat_get","fd_prestat_get","fd_prestat_dir_name","fd_read","fd_seek","fd_write","proc_exit"],"exports":[{"name":"memory","kind":"memory"},{"name":"_start","kind":"function"}],"memoryPages":[2,1536],"startSection":false,"guestInstances":0}
64dae1cf5080f3435ed4a06af7a371f9501f4bb459c6af081b28f3a627bf0bf7  l1-runner-poc/ml-wasi-preflight/upstream-src/build/tools/wasmtime-v51.0.0-x86_64-linux/wasmtime

```
