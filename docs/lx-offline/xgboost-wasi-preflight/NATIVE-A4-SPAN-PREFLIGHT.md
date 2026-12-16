# XGBoost A4 direct dependency and preflight

A3 stopped in TU 012 because the upstream span header depends on the transitive declaration of `std::terminate`. A4 directly includes its standard `<exception>` header after `<cstdio>` in the disposable source tree. This is one added include; none of the safety checks, learner math, training, prediction or serialization code changed.

- Original Git blob of `include/xgboost/span.h`: `6692d2f68b734b68f7545fbfa00f285ba6147748`.
- Adapted header SHA-256: `9f91cdcac99400ada71d28bef4fbaf2915d96ba5d4ba5d4386629344a98f2cdc`.
- Updated source-staging script SHA-256: `6de5a9872717e59b824c8867690ba6d3eec87acf699dddca2002e72f6a313201`.
- Restored and verified the same 425-file source manifest using the two official pinned archives after cloud scratch reset.
- Pinned SDK clang binary SHA-256 `061f88b9f4c48f3742434c2513d5038ab7fa4dc27abff5cb13b5eaedcb51d6ea`. With target wasm32-wasip1 and previous endian/thread/exception flags, syntax-only checks passed for standalone `xgboost/span.h`, the previous failing `allgather.cc`, neighboring `allreduce.cc`, `broadcast.cc`, `coll.cc`, `comm_group.cc`, and platform-sensitive `src/common/io.cc` and `threading_utils.cc`. No object/link/guest was produced by the checks.
- The following original TU source identities are derived by the immutable A3 source list and object order. A3 observed 12 objects; cloud scratch reset, so no object-byte reuse or hashes are assumed. A4 must rebuild, and must stop on first error or timeout. Existing ABI and memory controls stay in effect.

| A3 order | Repo | Translation unit | Pinned source Git blob |
|---:|---|---|---|
| 000 | dmlc-core | `src/config.cc` | `c6940d4d85767a219f61182cc24c590eff61b5bf` |
| 001 | dmlc-core | `src/data.cc` | `a3f32dbf3a83f415c0f2f1a7c662bd38ad8ed19b` |
| 002 | dmlc-core | `src/io.cc` | `732f304abd0865c64a108c7f41d3439e990269a7` |
| 003 | dmlc-core | `src/recordio.cc` | `1bd712399bb8c7a4bffc9b98e5f069c68ff0e934` |
| 004 | dmlc-core | `src/io/line_split.cc` | `3096a135f787a47be68990a940675b8027e7f7a6` |
| 005 | dmlc-core | `src/io/recordio_split.cc` | `78c5408cee75e800095f0e546e8ecbbcbfe66ffd` |
| 006 | dmlc-core | `src/io/indexed_recordio_split.cc` | `8a32ad86486134fc87f4de7e2861a7613d42f771` |
| 007 | dmlc-core | `src/io/input_split_base.cc` | `a82663340fa57a7f180b13604bf826dbbb92820d` |
| 008 | dmlc-core | `src/io/filesys.cc` | `086bc8d8980ef835a1f7c220598e58aef1a8758c` |
| 009 | dmlc-core | `src/io/local_filesys.cc` | `e51cba8eaa3bbc548dddff9508c0bda45147279b` |
| 010 | xgboost | `src/c_api/c_api.cc` | `3fbfbc8b9792de9b58cac207d77ebd895e7366b9` |
| 011 | xgboost | `src/c_api/c_api_error.cc` | `59dfb8854dc38c891296adf14d31bdad462ab90a` |
