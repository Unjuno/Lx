# XGBoost native A3: terminal compiler failure

- Original source/candidate: `05d6510271dbc65b5fd8d0e3905b9aa6c5cf0ef6`; remote start: `7f5982dacca7c2ecdb91f9762275c7419058622c`.
- Started 2026-12-16 03:36:20 UTC, stopped 03:37:21 UTC (61 s), compiler exit **1**. Single attempt within the 720-s guard; no replay, linker, target admission or guest.
- Verified SDK/source/recipe. Target recorded `__wasi__=1`, `__wasm32__=1`, and `__BYTE_ORDER__=__ORDER_LITTLE_ENDIAN__` with little-endian value 1234.
- Twelve complete objects were observed, including both earlier dmlc failure sites and the original XGBoost `c_api.cc` and `c_api_error.cc`. Failed at TU 012, `src/collective/allgather.cc`.
- First diagnostic: `include/xgboost/span.h:187:5: error: no member named 'terminate' in namespace 'std'`. The upstream KERNEL_CHECK invokes `std::terminate` without directly including its standard `<exception>` declaration. The 17 errors all mention that same unavailable name. Any proposed remedy must preserve all checks; no patch or retry is part of this receipt.
- Local start SHA-256 `701b48d735f186295f9025120a0ab5fc462a9c61cf752aea6cd0ce178bc2a5ac`.
- Local terminal SHA-256 `9e307d70757ddef90714e78f5350ca7cddd05125c90703091e0aa2affb74fc66`.
- Compiler diagnostic SHA-256 `1eef479cb9e11338a7be12a7030b85b46e828d5f9a2a2b961f1345b0f3a37880`. TU order SHA-256 `0a414f4bcf7651e051e35f1ccaba15b63870644abde8627089e6553925d0523b`.
