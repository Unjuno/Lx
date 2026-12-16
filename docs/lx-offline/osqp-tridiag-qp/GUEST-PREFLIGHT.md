Zero-instance gate, no guest executed. `coupled.json` 8f891945f0d1a29b27a5e81219b779908d7e404cfb9a34086c9043fa4954f798 maps to canonical 72-byte stdin SHA fa3b99221bb50cc7bb2ed3bf1c4a000a24e9f9905a5d12aeebe247d3d818253d, neighboring signed coefficients +1 and −1. Exact x=(1,2,1), y=(-1,2,0,0), primal and lower bound −23/2.

```text
tridiag_qp ee89ccf04490f3e9aec657072df3f8a1bcecab29fd4e5abfee55040b51cdf10b
run_tridiag_qp 52d1caf7363fca00d1ad7e4108e1ec577638e966f90ab34aec30d4a05a2d4471
PASS: identity, signed wire fields, pipe bytes+EOF, both output caps, timeout, exact certificate
{"sha":"716128ee18169a9602ff73d10a31b3b9cd4c151d6e10e4013831549ba525ba91","bytes":76605,"imports":["clock_time_get","fd_close","fd_fdstat_get","fd_prestat_get","fd_prestat_dir_name","fd_read","fd_seek","fd_write","proc_exit"],"exports":[{"name":"memory","kind":"memory"},{"name":"_start","kind":"function"}],"memoryPages":[2,1536],"startSection":false,"guestInstances":0}
64dae1cf5080f3435ed4a06af7a371f9501f4bb459c6af081b28f3a627bf0bf7  l1-runner-poc/ml-wasi-preflight/upstream-src/build/tools/wasmtime-v51.0.0-x86_64-linux/wasmtime

```
