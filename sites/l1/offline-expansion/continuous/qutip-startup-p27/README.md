# QuTiP 5.2.0 startup-prefix diagnostic (P27)

One bounded offline WASI call reached the original `qutip/__init__.py:6`; `from ctypes import cdll, CDLL` in `settings.py` already succeeded via the runtime's names-only stand-in. The staged prefix intentionally lacked generated `qutip.version`. The expected-blocker oracle therefore failed, correctly rejecting the earlier hypothesis. This is not a full package import, Qobj result, native loader success, or Sites result. See [terminal record](qobj-prefix-terminal.json) and [amended PySCF static note](../pyscf-public-boundary/).
