"""Fixed scientific checks for the eventual metered, statically linked LX WASI guest."""
import importlib
import json
import sys


def main():
    if sys.platform != "wasi" or sys.version_info[:3] != (3, 15, 2):
        raise SystemExit("requires the pinned CPython 3.15.2 WASI guest, not a host or a substitute")
    import numpy as np
    import pywt

    if (np.__version__, pywt.__version__) != ("2.5.4", "1.8.0"):
        raise ValueError("wrong NumPy or PyWavelets version")
    builtin = ("numpy._core._multiarray_umath", "pywt._extensions._pywt",
               "pywt._extensions._dwt", "pywt._extensions._cwt", "pywt._extensions._swt")
    for name in builtin:
        mod = importlib.import_module(name)
        if mod.__spec__.name != name or mod.__spec__.origin != "built-in":
            raise ValueError(f"module not registered at its original dotted native name: {name}")

    # Original Linux case (verify_linux_cpu.py L15): keep default multilevel choice.
    x = np.arange(16, dtype=float)
    coeff = pywt.wavedec(x, "db2", mode="periodization")
    restored = pywt.waverec(coeff, "db2", mode="periodization")
    if [c.shape for c in coeff] != [(4,), (4,), (8,)] or not np.allclose(restored, x, atol=1e-10):
        raise ValueError("legacy db2 periodization even-length round trip failed")

    report = {
        "schema": "lx.pywavelets-legacy-db2/v1",
        "native_modules": list(builtin),
        "legacy_1d": {"coefficients": [c.tolist() for c in coeff], "reconstructed": restored.tolist()},
        "numpy": np.__version__,
        "pywavelets": pywt.__version__,
    }
    payload = json.dumps(report, allow_nan=False, separators=(",", ":"), sort_keys=True)
    if len(payload.encode("utf-8")) + 1 >= 4000:
        raise ValueError("result exceeds the local acceptance cap")
    print(payload)


if __name__ == "__main__":
    main()
