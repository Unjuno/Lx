# CPython 3.15 WASIp1: stock DuckDB dotted built-in registration (source only)

This inert source checkpoint preserves an optional extension of the CPython
`Programs/python.c`-derived entry point and a future actual guest identity
gate. It is not a build, a compiled artifact, a runtime deployment or a
passing scientific fixture.

## Provenance

* CPython: [5e58eaad7c58df58dfa8ea549c87996e01dd1077](https://github.com/python/cpython/tree/5e58eaad7c58df58dfa8ea549c87996e01dd1077), including
  [Programs/python.c](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Programs/python.c),
  [Lib/importlib/_bootstrap.py](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Lib/importlib/_bootstrap.py#L892-L921),
  [Python/import.c](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Python/import.c#L2475-L2596)
  and [Python/importdl.c](https://github.com/python/cpython/blob/5e58eaad7c58df58dfa8ea549c87996e01dd1077/Python/importdl.c#L153-L176).
  The repository's existing [CPYTHON-LICENSE](../../../../fixtures/site-wasi/CPYTHON-LICENSE) is byte-identical to the pinned upstream LICENSE
  (SHA-256 `b0e25a78cffb43f4d92de8b61ccfa1f1f98ecbc22330b54b5251e7b6ba010231`).
* DuckDB 1.3.0: [71c5c07cdd295e9409c0505885033ae9eb6b5ddd](https://github.com/duckdb/duckdb/tree/71c5c07cdd295e9409c0505885033ae9eb6b5ddd).
  Its stock [duckdb/__init__.py](https://github.com/duckdb/duckdb/blob/71c5c07cdd295e9409c0505885033ae9eb6b5ddd/tools/pythonpkg/duckdb/__init__.py)
  imports the real native `.duckdb` module; [duckdb_python.cpp](https://github.com/duckdb/duckdb/blob/71c5c07cdd295e9409c0505885033ae9eb6b5ddd/tools/pythonpkg/duckdb_python.cpp#L1010-L1073)
  defines the genuine binding initializer. This checkpoint does not contain
  DuckDB upstream source.
* pybind11 3.1.0 source candidate:
  [97bf890db679505a14dfe547a5e77bb2bd05dc90](https://github.com/pybind/pybind11/tree/97bf890db679505a14dfe547a5e77bb2bd05dc90).
  [PYBIND11_MODULE](https://github.com/pybind/pybind11/blob/97bf890db679505a14dfe547a5e77bb2bd05dc90/include/pybind11/detail/common.h#L449-L496)
  returns a multi-phase module definition; the actual
  [create slot](https://github.com/pybind/pybind11/blob/97bf890db679505a14dfe547a5e77bb2bd05dc90/include/pybind11/pybind11.h#L1569-L1607)
  uses the full `spec.name` for module creation/cache. This is a source
  prerequisite, not proof that an actual target compiler used these headers.
  No pybind11 upstream source is included here.

## Selected behavior and limits

The entry preserves the pre-existing real `polars.polars` registration.
Leave `LX_DUCKDB_STATIC_BINDING` **undefined** for OFF (not defined as 0:
the condition is `#ifdef`). The source with those two conditional blocks
removed is byte-identical to the preceding Polars entry.

Define `LX_DUCKDB_STATIC_BINDING` only in a selected genuine static
WASIp1 guest build whose authenticated stock Python binding provides
`PyInit_duckdb` and whose actual pure package is present. The ordinary
CPython inittab lookup uses the full name `duckdb.duckdb`, and the
pybind11 3.1.0 multi-phase create slot uses the incoming full module spec.
No dynamic extension loader, `sys.modules` alias or fabricated module is
needed. Do not transfer this conclusion to legacy single-phase modules
or generated Cython modules without their own actual source and ABI proof.

Before accepting a selected linked guest, prove the physical native symbol
and strict real provider closure, exact target headers/ABI, package identity,
and actual guest import using `check-duckdb-native-import.py` with authentic
CPython and DuckDB. The gate checks native module identity, package re-exports,
version and real connection construction. It does not prove Arrow registration,
Table stream ownership or the scientific result. The unchanged original
Arrow–Polars–DuckDB same-guest workload, genuine Arrow providers and its
actual results remain mandatory. This source checkpoint makes no claim of
production size fit, successful compilation, execution or deployment.

## Files

* `python-dotted-duckdb.c`: 613 B, SHA-256 `e231ca60601346e89146ea9be5872762c21b7c2e42e6e3bd0aa7162866da0c8e`.
* `check-duckdb-native-import.py`: 1271 B, SHA-256 `1c0cee7dd2d84839fd06eaee1c171af8aed50e5a30e39ebf7b380bb4c1d26150`.
