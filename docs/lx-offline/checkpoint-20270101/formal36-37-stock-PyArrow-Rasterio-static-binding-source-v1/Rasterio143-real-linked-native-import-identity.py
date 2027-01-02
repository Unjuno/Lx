"""Selected linked Rasterio guest identity preflight.
Not the original scientific fixture; run that unchanged in a fresh guest.
"""
import importlib.machinery
import sys

NATIVE = [
  "rasterio._base",
  "rasterio._io",
  "rasterio._features",
  "rasterio._env",
  "rasterio._warp",
  "rasterio._fill",
  "rasterio._err",
  "rasterio._example",
  "rasterio._version",
  "rasterio.crs",
  "rasterio.shutil",
  "rasterio._transform",
  "rasterio._filepath",
  "rasterio._vsiopener"
]
REQUIRED_STOCK_IMPORTS = (
    "rasterio._io", "rasterio._base", "rasterio.crs",
    "rasterio._env", "rasterio._err",
    "rasterio._vsiopener", "rasterio._version",
    "rasterio._transform", "rasterio._warp",
)
for name in NATIVE:
    if sys.builtin_module_names.count(name) != 1:
        raise RuntimeError("missing or duplicate genuine built-in: " + name)

import rasterio
if rasterio.__version__ != "1.4.3":
    raise RuntimeError("stock Rasterio package mismatch")
# Execute the genuine stock Env driver-registration path, including its
# compiled supporting providers. Generated Cython dependency evidence is
# still required separately; do not infer a Python import from a cimport.
with rasterio.Env() as env:
    if "GTiff" not in env.drivers():
        raise RuntimeError("real GTiff driver not registered")
for name in REQUIRED_STOCK_IMPORTS:
    module = sys.modules.get(name)
    if module is None:
        raise RuntimeError("expected stock native import missing: " + name)

# Do not force optional imports to fabricate the stock import graph.
# Check every Rasterio native extension that actual stock import loaded.
for name in NATIVE:
    if name not in sys.modules:
        continue
    module = sys.modules[name]
    spec = module.__spec__
    if not (
        module.__name__ == name
        and spec.name == name
        and spec.origin == "built-in"
        and spec.loader is importlib.machinery.BuiltinImporter
        and getattr(rasterio, name.rsplit(".", 1)[1], None) is module
    ):
        raise RuntimeError("real full-name Rasterio built-in identity mismatch: " + name)
print("GO: stock Rasterio native registry, GTiff driver and observed import identity")
