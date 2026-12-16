Exact authenticated JSON `7b0bf27bb6e172e81f114f21ccd6136571e46b653b1ab5ef68adb2ce5f9c3a2e` maps to 132 bytes `641eeab9a4efeb0061c17bbb1f083fd881a718fe62d026541a6c9c40fda9060c`. Verify both before a privacy-limited, closed-ended stdin transfer. Exact primal `(5,2,1)`, x+y=3, cap x=2 active, slack `(0,0,5,3,4)`, dual `(-12/5,6/5,1,-3/5,-4/5)`, primal objective and genuine dual bound 5. 650M fuel, 20s wall, 96MiB, 2,000 bytes each stream, only narrow fd0 input, no inherited terminal/preopens/env/network. Not yet run.

```text
data_soc 1787e478f0febb1b31f2f3b646fce822e74b6f216d8768621efba6ca0b8a12fb
run_data_soc 43da29650411a1fb10dd78ac1dcdde1822f4dd333f4d8539fda61971475406c4
PASS: exact signed input blocks, private pipe EOF, two output caps, host wall and analytic cone certificate
{"sha":"60ccb43d8ca608e04e53ac6579b5f3bd8e7e3974eebdadbb67df485b9a8f8414","bytes":86840,"imports":["clock_time_get","fd_close","fd_fdstat_get","fd_read","fd_seek","fd_write","proc_exit"],"exports":[{"name":"memory","kind":"memory"},{"name":"_start","kind":"function"}],"memoryPages":[2,1536],"startSection":false,"guestInstances":0}
64dae1cf5080f3435ed4a06af7a371f9501f4bb459c6af081b28f3a627bf0bf7  l1-runner-poc/ml-wasi-preflight/upstream-src/build/tools/wasmtime-v51.0.0-x86_64-linux/wasmtime
MemAvailable:    5354880 kB
Filesystem     1M-blocks  Used Available Use% Mounted on
/dev/vdb           19987 17498      1449  93% /workspace

```
