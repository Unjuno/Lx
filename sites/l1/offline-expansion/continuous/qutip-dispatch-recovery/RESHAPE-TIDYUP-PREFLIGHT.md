# QuTiP tidyup and reshape: object preflight only

Upstream: [QuTiP 5.2.0 data sources](https://github.com/qutip/qutip/tree/d1ce80d4e982a1fbcbd0efc9c4bbceb6f963e077/qutip/core/data). Original staged objects and journals were not found after reset. The recovered source pins below are not build results.

| Source under qutip/core/data | Bytes | Git blob | SHA-256 |
| --- | ---: | --- | --- |
| tidyup.pyx | 4819 | ee9d7c8dc7999c4230130387cb75cbe6d214e29e | e81c264b0f6ecf0c4bc28f852dba108f8ae87db2b504018b5cf3f9b0e1d629f8 |
| tidyup.pxd | 331 | c1c6acc264d0c64322ab86bbf0e810f4fc04692f | 383a34c8deabc70545390102cf2daac1661b14fbdda0e06658e520e65ef55b85 |
| reshape.pyx | 10501 | daec00827254889813fa17b55f10408189f485c8 | 3d5aacc172c3177964370c99c63e1ce33b01820088d45c9c287621fa7399744e |
| reshape.pxd | 661 | e8118b3495a20e7b17d8d8683d28d813b019f387 | 41f49cb87120656760472ef3f9e0425780658cf3f83b71804a25519ce92bbf54 |

Both native modules use the genuine SciPy `cython_blas` `zcopy` capsule and import QuTiP dispatch at runtime. Retained provider object (99,070 B, SHA-256 `6ad0b24b6f928a701167ae0169ca1cd45a1737d13bbf882dfe29b66f04327d37`) has the wrapper/initializer. The retained WASI OpenBLAS 0.3.34 archive (SHA-256 `81d7c1f41050e67a6751631d4052991e82eea64bd6771d0288a4edb5165bc234`) has one definition each of `zcopy_` and `zcopy_k`. This is a static symbol audit, not evidence of runtime capsule loading.

Object-only sequence: `tidyup` before `reshape`, separate attempt markers. Require writable scratch, pinned Cython/Clang/SDK, original headers and SciPy declaration, 128 MiB free, 8 MiB per output and 45/45/5 s for Cython/Clang/symbol scan. Verify the actual dependency files, original integer dtype header, and C++ `scipy.linalg.cython_blas`/`zcopy` references; missing evidence stops the compile/acceptance path. Require a relocatable Wasm object and exactly one defined matching `PyInit_` symbol. Do not replay an unresolved attempt. No compile, link, import or guest was run for either module.
