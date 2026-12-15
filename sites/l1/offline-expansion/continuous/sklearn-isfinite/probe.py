"""Isolated original scikit-learn 1.6.1 fused float memoryview test."""
from array import array
from importlib.machinery import BuiltinImporter
from importlib.util import module_from_spec
import sys

name = "sklearn.utils._isfinite"
assert name in sys.builtin_module_names and "sklearn" not in sys.modules
spec = BuiltinImporter.find_spec(name)
assert spec and spec.loader is BuiltinImporter and spec.origin == "built-in"
module = module_from_spec(spec)
sys.modules[name] = module
spec.loader.exec_module(module)
assert module.__name__ == name and sys.modules[name] is module
check = module.cy_isfinite
assert check.__module__ == name and type(check).__name__ == "fused_cython_function"
assert [(s.name,s.value) for s in module.FiniteStatus] == [
    ("all_finite",0),("has_nan",1),("has_infinite",2)]
cases = (
    ([0., -3., .125], False, 0),
    ([0.,float('nan')], False, 1),
    ([0.,float('nan')], True, 0),
    ([0.,float('inf')], False, 2),
    ([0.,float('-inf')], False, 2),
    ([0.,float('nan'),float('inf')], True, 2),
)
for dtype in ("f","d"):
    for data,allow,expected in cases:
        actual=check(array(dtype,data),allow_nan=allow)
        assert int(actual)==expected, (dtype,data,allow,actual,expected)
assert "sklearn" not in sys.modules and "sklearn.utils" not in sys.modules
print("PASS: original sklearn 1.6.1 _isfinite builtin, 12 cases")
