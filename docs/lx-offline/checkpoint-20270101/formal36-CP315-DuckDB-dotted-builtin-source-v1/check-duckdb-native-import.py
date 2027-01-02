"""Actual same-guest gate for a linked stock DuckDB Python binding.
Run with the selected CP315 guest and authenticated stock pure packages.
This gate is not the original Arrow/Polars/DuckDB formal fixture.
"""
import importlib
import importlib.machinery
import sys

NAME = "duckdb.duckdb"
if NAME not in sys.builtin_module_names or sys.builtin_module_names.count(NAME) != 1:
    raise RuntimeError("exactly one native DuckDB builtin registration required")

import duckdb
native = importlib.import_module(NAME)
spec = native.__spec__
if not (
    native is sys.modules[NAME]
    and duckdb.duckdb is native
    and native.__name__ == NAME
    and spec.name == NAME
    and spec.origin == "built-in"
    and spec.loader is importlib.machinery.BuiltinImporter
    and duckdb.connect is native.connect
    and duckdb.DuckDBPyConnection is native.DuckDBPyConnection
    and duckdb.__version__ == "1.3.0"
    and native.__version__ == duckdb.__version__
):
    raise RuntimeError("real full-name stock DuckDB native import identity mismatch")

con = duckdb.connect()
try:
    if not isinstance(con, native.DuckDBPyConnection):
        raise RuntimeError("real stock native connection type mismatch")
finally:
    con.close()
print("GO: exact native DuckDB builtin identity")
