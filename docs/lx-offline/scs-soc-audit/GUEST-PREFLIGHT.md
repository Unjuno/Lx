Fixed immutable radius fixture C SHA `afb0366e83f05d6b93fa404ed49e9453dfce40eeedf8700584c03bf6cbdfcbc8`: no guest input. Predicted x=(5,3,4), s=(0,0,5,3,4), y=(-3/5,-4/5,1,-3/5,-4/5), primal and dual=5. Independent exact cone domains, zero rows, stationarity, gap and complementarity all required. 650M instruction fuel; 20s host and engine, 96MiB, 2,000 bytes each stream; no preopens/env/network/threads/terminal input. Full zero-instance preflight:

```text
verify_radius 8028859f832f3387d3d50d9f78345374d943ca1b34c074c4435e975a14bd97f4
run_radius_once 9f481a14adbed610ee2029f02cf0d9f004663eb970a63d6670377eaf9268cc3d
PASS no stdin, both stream overflow, wall timeout, exact rational SOC witness
{"sha":"50ebee9aaa7bc152a1fe42322f2fe67439701989b0ba607a796f2fefc5fdc530","bytes":84703,"imports":["clock_time_get","fd_close","fd_fdstat_get","fd_seek","fd_write","proc_exit"],"exports":[{"name":"memory","kind":"memory"},{"name":"_start","kind":"function"}],"memoryPages":[2,1536],"startSection":false,"guestInstances":0}
64dae1cf5080f3435ed4a06af7a371f9501f4bb459c6af081b28f3a627bf0bf7  l1-runner-poc/ml-wasi-preflight/upstream-src/build/tools/wasmtime-v51.0.0-x86_64-linux/wasmtime
MemAvailable:    5348016 kB
Filesystem     1M-blocks  Used Available Use% Mounted on
/dev/vdb           19987 17498      1450  93% /workspace

```
