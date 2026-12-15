"""Probe native-module registration only; do not import packages or fit a model."""
from importlib.machinery import BuiltinImporter
import json
import sys

if sys.platform != "wasi":
    raise SystemExit("WASI registry required")
package = "sklearn.cluster."
required = tuple(package + name for name in (
    "_k_means_common", "_k_means_elkan", "_k_means_lloyd", "_k_means_minibatch",
))
controls = ("sklearn.tree._tree", "sklearn.utils._openmp_helpers", "scipy.cluster.vq._vq")
actual = {name: BuiltinImporter.find_spec(name) is not None for name in required + controls}
assert not any(actual[name] for name in required)
assert all(actual[name] for name in controls)
print(json.dumps({"kind":"lx.builtin-registration/v1","builtin":actual},sort_keys=True,separators=(",",":")))
