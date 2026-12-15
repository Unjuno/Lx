"""Single extension probe; do not execute sklearn package initialization."""
from importlib.machinery import BuiltinImporter
from importlib.util import module_from_spec
import sys
from types import BuiltinFunctionType

name = "sklearn.__check_build._check_build"
assert name in sys.builtin_module_names
assert "sklearn" not in sys.modules
spec = BuiltinImporter.find_spec(name)
assert spec and spec.loader is BuiltinImporter and spec.origin == "built-in"
module = module_from_spec(spec)
sys.modules[name] = module
spec.loader.exec_module(module)
assert sys.modules[name] is module
assert module.__name__ == name
f = module.check_build
assert type(f) is BuiltinFunctionType or type(f).__name__ == "cython_function_or_method"
assert f.__module__ == name
assert f() is None
assert "sklearn" not in sys.modules
print("PASS: original sklearn 1.6.1 _check_build builtin only")
