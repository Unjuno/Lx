# Fixed legacy chunked sum in LX

This reproduces the **calculation**, not Dask. The [legacy Dask case](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_engineering.py) sums integer values 0 through 99,999 with a maximum of 8,192 values per chunk. Here a standalone Python fixture processes all values in 13 chunks: twelve of 8,192 and one of 1,696. It serializes the receipts, then reads them in reverse order and recovers **4,999,950,000** without reprocessing the original values.

Each receipt has the chunk ID, start, exclusive stop, count and sum. Recovery checks the complete partition against a separate endpoint formula and rejects a missing ID, a repeated ID even when the number of receipts is correct, and a corrupt range/count/sum. It makes no claim of persistent storage or restart recovery: the serialization test occurs inside one guest. Dask, a scheduler, process pools and package installation are not used.

## Evidence

- Host: five tests pass, including independent sums of every expected integer range, no chunk reprocessing in recovery, and missing, duplicate, malformed and corrupt receipt rejection.
- [Archived local LX WASI evidence](archived-wasi.json): one CPython 3.15.2 guest, exit 0, empty stderr, no termination error. **38,297,788 fuel** under the 130,000,000 cap and 2.889 seconds on the measured local environment. All **995 stdout bytes** matched the independent JavaScript interval oracle. SHA-256: `4bcb9227c9cad5313bc8d7fb982e71169b27bd3bba9d001accaed701e48a58db`.
- The exact archived WASM, Python ZIP, loader and nine shim inputs were checked before starting the guest. No current Site, named-output transport, GitHub CI, Dask API or arbitrary-size job was tested.

```sh
python3 -B -m unittest -v test_wasi_legacy_chunk_sum
node verify_archived_wasi.mjs "$ARCHIVED_CHECKOUT"
```

Supply an already-present reviewed legacy checkout with the exact `dist/server/wasi` loader, WASM and shim and `fixtures/site-wasi/research-integrated.zip.gz`. The verifier refuses missing or changed inputs. No installation or network access is needed.
