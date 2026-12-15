"""Build a bounded-only scipy.optimize module using an exact SciPy kernel."""
import ast
import hashlib
from pathlib import Path
import sys

PIN = "f5ad5bc0ec01d9f0adafad622631a59ab8efc90019f41efbbef19c8b2feaf430"
WANTED = ("OptimizeResult", "OptimizeWarning", "_check_unknown_options",
          "is_finite_scalar", "_print_success_message_or_warn", "_endprint",
          "_minimize_scalar_bounded")

WRAPPER = '''
def minimize_scalar(fun, bracket=None, bounds=None, args=(), method=None,
                    tol=None, options=None):
    """Bounded-only SciPy profile; requires bounds and a scalar objective."""
    if method is not None and (not isinstance(method, str) or method.lower() != "bounded"):
        raise NotImplementedError("only the bounded method is bundled")
    if bounds is None:
        raise ValueError("bounds are required for the bounded method")
    if not isinstance(args, tuple):
        args = (args,)
    options = dict(options or {})
    if tol is not None:
        if "xatol" not in options:
            warnings.warn("Method 'bounded' does not support relative tolerance in x; "
                          "defaulting to absolute tolerance.", RuntimeWarning, stacklevel=2)
            options["xatol"] = tol
        else:
            options.setdefault("xtol", tol)
    if isinstance(options.get("disp"), bool):
        options["disp"] = 2 * int(options["disp"])
    result = _minimize_scalar_bounded(fun, bounds, args, **options)
    result.fun = np.asarray(result.fun)[()]
    result.x = np.reshape(result.x, result.fun.shape)[()]
    return result
'''

def generate(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("unexpected SciPy source")
    source = raw.decode()
    nodes = {getattr(n, "name", None): n for n in ast.parse(source).body}
    status = next(n for n in ast.parse(source).body if isinstance(n, ast.Assign)
                  and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "_status_message")
    parts = [source.split("\n\n")[0],
             "import warnings\nimport numpy as np\nfrom numpy import sqrt\n"
             "from scipy._lib._util import _RichResult\n"
             "__all__ = ['minimize_scalar', 'OptimizeResult', 'OptimizeWarning']",
             ast.get_source_segment(source, status)]
    parts += [ast.get_source_segment(source, nodes[n]) for n in WANTED]
    return "\n\n".join(parts) + "\n\n" + WRAPPER

if __name__ == "__main__":
    with Path(sys.argv[2]).open("x") as f:
        f.write(generate(Path(sys.argv[1])))
