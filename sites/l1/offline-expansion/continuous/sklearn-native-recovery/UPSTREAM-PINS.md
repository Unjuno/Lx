# scikit-learn 1.6.1: native reconstruction pins

This is a source manifest, not a new build or an import result. Target: WASI SDK 34.0, wasm32-wasip1, CPython 3.15.2, Cython 3.3.0. Use the release Cython directives from the two pinned Meson files. For the non-OpenMP helper, preserve `-fno-openmp -U_OPENMP`.

Source bodies must match the following Git blob IDs from the official [1.6.1 source](https://github.com/scikit-learn/scikit-learn/tree/1.6.1):

| Path | Git blob SHA-1 |
| --- | --- |
| COPYING | e1cd01d5845788ea1db826d10d37bb24e71d1bbb |
| sklearn/meson.build | eaf1b98e60cc28b5e3b98583745200b4975d61de |
| sklearn/utils/meson.build | c7a6102b956e8f46828767f6b77727b4220d8fcb |
| sklearn/__check_build/_check_build.pyx | 0409e73f5e96dc3a4c27889fa44eda8a17d36ef9 |
| sklearn/utils/_isfinite.pyx | 41fb71aee40c0214048d471e224e64bb0ace805f |
| sklearn/utils/_typedefs.pxd | f77227466158055ba2a2d4c8db51f235400c7801 |
| sklearn/utils/sparsefuncs_fast.pyx | 23261c59de3204ad4155a8e87ca2d316da598c57 |
| sklearn/utils/murmurhash.pyx | fee239acd98fb94d105db5b3ae04932e0e6a75a7 |
| sklearn/utils/murmurhash.pxd | 126674bfa7e796f4cdc7c906005ab34e906816a1 |
| sklearn/utils/src/MurmurHash3.cpp | b1a56ff5760e08f95ef43fa857e694d7fa584e95 |
| sklearn/utils/src/MurmurHash3.h | 8bfaca6ba52b962b820270fb1722fdc25b0de8fb |
| sklearn/utils/_openmp_helpers.pyx | 88dca51089c56629aa2e59f98359aa4ee5a39027 |
| sklearn/utils/_openmp_helpers.pxd | a7694d0be2d93b77fc89e7c8eb8d15338fe3ebb4 |

| Historical output, compare only after a recorded fresh attempt | SHA-256 |
| --- | --- |
| _check_build.o | f48bed8d78777984e9efe83d6c847c47f73bd12f518180a477343bc5f5341ad7 |
| _isfinite.o | f08a4b9d38220631d4155b1c49dcb25cea9e7eb44a837650b2c92b09e6ff309a |
| sparsefuncs_fast.o | e9074ed2c0cc1d645446526887011ec111afea8439bcb5a0a608f25456de51bd |
| murmurhash.o | e98e8ce992db13c5eaffc360dd15f34f420285920f94d916ade8493d50e0d200 |
| MurmurHash3.o | a1aebe5f584e96bd42e56640e9ffd3ddafbf7c928de3de959a8938ae3b515463 |
| _openmp_helpers.o | c4a1e66ee87d1ff5ac7b88df524c93e650c279ce935c3c52b5a5973870846081 |
| Five-helper metered WASM (32,945,641 B) | d3f264dbe4d3bbd554545f967313dda4118805a49f1335ea9f56718234e80b80 |

Tool pins: Clang `061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea`; llvm-nm `54cfa94e7cbf1e4c13b7be58c4df63c7d1981f69898187f9e289e44ce8f135f0`; wasm-ld `ec1daef61bc84256bf7c4a8491b3ea9abcc7163d9aaf6aa8e8bc6faa18f99043`; Cython Compiler/Main.py `d23ce6b6add77741f3ca2503c589e1b1a92a17644cc0071edad4993755df2b57`; WASI pyconfig.h `cd3cc769fbf9af8c64e327b6f0e24fb24ea44e375a047a661ae606b2b3ed2456`; libpython `951f3346912a5c3cf5b46e6671a9ee36818c84435742f54088e6405327cba475`. Serial dependencies (joblib 1.5.3 and threadpoolctl 3.6.0) are separately pinned to ZIP SHA-256 `40086b84f61d9376eb06cc953872483f3af632257d8e4e0831310b8e981e30b0`.

Verify real `PyInit` symbols, the C++ wrapper's original `MurmurHash3_x86_32` provider and lack of OpenMP runtime references. Do not substitute similarly named objects from another release. Historical hashes do not establish that files are still retained. Prior five-helper loader admission did not exercise package startup, `BaseEstimator`, model training or Sites.
