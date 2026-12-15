# Python native-loading boundary (static)

LightGBM 4.6.0 reaches `libpath.py` through `basic.py` and uses `ctypes.cdll.LoadLibrary` for its native library. XGBoost 3.0.2 reaches `ctypes` through `collective.py` and later uses the same native-loading route in `core.py`. The inspected archived CPython configuration did not register native `_ctypes`, but that alone does not cause an observed `import ctypes` failure: the separately tested sparse LX profile has a names-only compatibility layer, documented by the [QuTiP probe](../qutip-startup-p27/) and [PySCF static analysis](../pyscf-public-boundary/). Native `CDLL` loading remains unsupported in that profile. The vendor Linux wheels carry ELF libraries, not static WASI extensions.

Neither Python package was run in this diagnostic. The successful native [LightGBM](terminal.json) and [XGBoost](../native-xgboost-runtime/terminal.json) scores are separate, scoped C++ evidence and do not establish Python package compatibility.
