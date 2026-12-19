"""Observe genuine fixed public-v59 SciPy dependencies, never a Control run."""
import importlib
import json
import sys
from types import BuiltinFunctionType

SIGNAL_EAGER = ("StateSpace", "TransferFunction", "cont2discrete", "tf2zpk", "zpk2tf")
LINALG_EAGER = ("eig", "eigvals", "matrix_balance", "norm")
CACHE = {}


def blocked(status, phase, detail, missing=None):
    detail = str(detail).encode("ascii", "backslashreplace").decode("ascii")
    detail = " ".join(detail.split())
    return {"status": status, "phase": phase,
            "detail": detail if len(detail) <= 180 else detail[:174] + " [cut]",
            "missing_module": missing if type(missing) is str and 0 < len(missing) <= 120 else None}


def error(status, phase, exc):
    return blocked(status, phase, type(exc).__name__ + ": " + str(exc), getattr(exc, "name", None))


def imported(module, phase):
    if module not in CACHE:
        try:
            CACHE[module] = importlib.import_module(module), None
        except Exception as exc:
            CACHE[module] = None, exc
    value, exc = CACHE[module]
    return value, error("import_error", phase, exc) if exc is not None else None


def implementation(fn):
    for _ in range(6):
        previous = getattr(fn, "__wrapped__", None)
        if previous is None:
            break
        fn = previous
    return getattr(fn, "__module__", None)


def probe(public, origins, native, other, evaluate):
    mod, issue = imported(public, "public_import")
    if issue:
        return issue
    try:
        apis = {name: getattr(mod, name, None) for name in origins}
        absent = sorted(name for name, fn in apis.items() if not callable(fn))
        if absent:
            return blocked("api_missing", "symbols", public + ": " + ", ".join(absent))
        eager_missing = sorted(name for name in other if not callable(getattr(mod, name, None)))
    except Exception as exc:
        return error("import_error", "symbol_lookup", exc)
    actual = {n: implementation(f) for n, f in apis.items()}
    if actual != origins:
        return blocked("origin_mismatch", "origin", repr(actual))

    kernels = {}
    if native:
        extension, expected = native
        backend, issue = imported(extension, "native_import")
        if issue:
            return issue
        for name in expected:
            fn = getattr(backend, name, None)
            if fn is None:
                return blocked("api_missing", "symbols", extension + "." + name)
            if not isinstance(fn, BuiltinFunctionType):
                return blocked("origin_mismatch", "origin", extension + "." + name + " is not a C builtin")
            kernels[name] = fn

    counts = {n: 0 for n in kernels}
    matches = {id(fn): n for n, fn in kernels.items()}

    def trace(_, event, fn):
        if event == "c_call":
            key = matches.get(id(fn))
            if key is not None:
                counts[key] += 1

    old = sys.getprofile()
    if kernels:
        try:
            sys.setprofile(trace)
        except Exception as exc:
            return error("execution_error", "trace", exc)
    try:
        values = evaluate(**apis)
    except Exception as exc:
        return error("execution_error", "call", exc)
    finally:
        if kernels:
            sys.setprofile(old)
    if any(n == 0 for n in counts.values()):
        return blocked("native_call_unobserved", "trace", repr(counts))
    return {"status": "measured", "origins": actual, "calls": counts,
            "values": values, "missing_control_symbols": eager_missing}


def state_space(tf2ss):
    blocks = tf2ss([1.0], [1.0, 1.0])
    if len(blocks) != 4 or any(a.shape != (1, 1) for a in blocks):
        raise ValueError("wrong transfer-function conversion shape")
    return [float(a[0, 0]) for a in blocks]


def legacy_spline(splprep, splev):
    spec, _ = splprep([[0., 1., 2.], [0., 2., 4.]], u=[0., .5, 1.], k=1, s=0)
    sample = splev([.25, .75], spec)
    if len(sample) != 2 or any(len(row) != 2 for row in sample):
        raise ValueError("wrong FITPACK interpolation shape")
    return [float(v) for row in sample for v in row]


def cubic_spline(make_interp_spline):
    f = make_interp_spline([-1., 0., 1., 2.], [2., 1., 0., 5.], k=3)
    sample = f([-.5, .5, 1.5])
    if sample.shape != (3,):
        raise ValueError("wrong spline shape")
    return [float(v) for v in sample]


def rotation(expm):
    sample = expm([[0., 1.], [-1., 0.]])
    if sample.shape != (2, 2):
        raise ValueError("wrong matrix exponential shape")
    return [float(v) for row in sample for v in row]


def main():
    if sys.platform != "wasi":
        raise RuntimeError("the dependency probe is not a host SciPy test")
    import numpy
    import scipy
    report = {"schema": "lx.control-scipy-dependency-probe/v1", "platform": sys.platform,
              "numpy": numpy.__version__, "scipy": scipy.__version__, "checks": {}}
    suites = (
        ("tf2ss", "scipy.signal", {"tf2ss": "scipy.signal._lti_conversion"},
         None, SIGNAL_EAGER, state_space),
        ("fitpack", "scipy.interpolate",
         {"splprep": "scipy.interpolate._fitpack_py", "splev": "scipy.interpolate._fitpack_py"},
         ("scipy.interpolate._fitpack", ("parcur", "splev")), (), legacy_spline),
        ("dierckx", "scipy.interpolate", {"make_interp_spline": "scipy.interpolate._bsplines"},
         ("scipy.interpolate._dierckx", ("evaluate_spline",)), (), cubic_spline),
        ("expm", "scipy.linalg", {"expm": "scipy.linalg._matfuncs"},
         ("scipy.linalg._internal_matfuncs", ("matrix_exponential",)), LINALG_EAGER, rotation),
    )
    for label, *args in suites:
        report["checks"][label] = probe(*args)
    print(json.dumps(report, sort_keys=True, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
