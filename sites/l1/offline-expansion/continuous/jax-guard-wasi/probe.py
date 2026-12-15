"""Genuine upstream JAX guard and the actual next import boundary, not a gradient test."""
import json
import sys
sys.path.insert(0, "/work/project.zip")

import jaxlib
from jaxlib import cpu_feature_guard as guard

name = "jaxlib.cpu_feature_guard"
assert jaxlib.__version__ == "0.5.3"
assert name in sys.builtin_module_names
assert guard.__name__ == name and guard.__spec__.origin == "built-in"
assert type(guard.check_cpu_features).__name__ == "builtin_function_or_method"
assert guard.check_cpu_features() is None

try:
    import jax
except ModuleNotFoundError as exc:
    trace = []
    tb = exc.__traceback__
    while tb:
        who = tb.tb_frame.f_globals.get("__name__", "")
        if who.startswith("jax."):
            trace.append([who, tb.tb_lineno])
        tb = tb.tb_next
    print(json.dumps(dict(guard=name, genuine_builtin=True, guard_return=None,
                          jaxlib=jaxlib.__version__, jax_import="BLOCKED", missing=exc.name,
                          traceback=trace, platform=sys.platform),
                     sort_keys=True,separators=(",", ":")))
    if exc.name != "jaxlib.utils" or not any(who=="jax._src.lib" for who,line in trace):
        raise
else:
    raise ValueError("unexpected full JAX import from diagnostic archive")
