"""Independent bounded verifier for a Control dependency probe, using stdlib only."""
from decimal import Decimal as D, localcontext
import json
import sys

MAX_BYTES = 3600
COS = D("0.54030230586813971740093660744297660")
SIN = D("0.84147098480789650665250232163029900")
GATES = {
    "tf2ss": ({"tf2ss": "scipy.signal._lti_conversion"}, (),
              ("StateSpace", "TransferFunction", "cont2discrete", "tf2zpk", "zpk2tf"),
              (D(-1), D(1), D(1), D(0))),
    "fitpack": ({"splprep": "scipy.interpolate._fitpack_py", "splev": "scipy.interpolate._fitpack_py"},
                ("parcur", "splev"), (), (D(".5"), D("1.5"), D(1), D(3))),
    "dierckx": ({"make_interp_spline": "scipy.interpolate._bsplines"},
                ("evaluate_spline",), (), (D(15)/8, D(1)/8, D(11)/8)),
    "expm": ({"expm": "scipy.linalg._matfuncs"}, ("matrix_exponential",),
             ("eig", "eigvals", "matrix_balance", "norm"), (COS, SIN, SIN.copy_negate(), COS)),
}
PHASES = {
    "import_error": {"public_import", "native_import", "symbol_lookup"},
    "api_missing": {"symbols"},
    "origin_mismatch": {"origin"},
    "execution_error": {"trace", "call"},
    "native_call_unobserved": {"trace"},
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def unique(pairs):
    obj = {}
    for name, val in pairs:
        require(name not in obj, "duplicate probe key")
        obj[name] = val
    return obj


def refuse(_):
    raise ValueError("nonfinite probe number")


def read(raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, "invalid probe byte count")
    require(raw.endswith(b"\n"), "incomplete probe output")
    try:
        return json.loads(raw.decode("ascii"), object_pairs_hook=unique,
                          parse_float=D, parse_constant=refuse)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("invalid bounded probe JSON") from exc


def number(val):
    require(type(val) in (D, int), "wrong probe value type")
    v = D(val)
    require(v.is_finite() and abs(v) <= 10 and abs(v.as_tuple().exponent) <= 100,
            "out-of-range probe value")
    return v


def verify(raw):
    root = read(raw)
    require(type(root) is dict and root.keys() == {"schema", "platform", "numpy", "scipy", "checks"}
            and root["schema"] == "lx.control-scipy-dependency-probe/v1"
            and (root["platform"], root["numpy"], root["scipy"]) == ("wasi", "2.5.4", "1.18.1"),
            "not the pinned v59 dependency observation")
    checks = root["checks"]
    require(type(checks) is dict and checks.keys() == GATES.keys(), "unexpected probe inventory")
    certified = {}
    for name, (origins, kernels, eager, expected) in GATES.items():
        row = checks[name]
        require(type(row) is dict and type(row.get("status")) is str, "invalid observation")
        status = row["status"]
        if status != "measured":
            require(row.keys() == {"status", "phase", "detail", "missing_module"}
                    and status in PHASES and type(row["phase"]) is str and row["phase"] in PHASES[status]
                    and type(row["detail"]) is str and 0 < len(row["detail"]) <= 180
                    and (row["missing_module"] is None or type(row["missing_module"]) is str
                         and 0 < len(row["missing_module"]) <= 120),
                    "malformed blocked observation")
            certified[name] = row
            continue
        require(row.keys() == {"status", "origins", "calls", "values", "missing_control_symbols"}
                and row["origins"] == origins, "measured API origin mismatch")
        calls, values, missing = (row[k] for k in ("calls", "values", "missing_control_symbols"))
        require(type(calls) is dict and set(calls) == set(kernels)
                and all(type(n) is int and 1 <= n <= 64 for n in calls.values()),
                "required true native calls were not observed")
        require(type(missing) is list and all(type(n) is str and n in eager for n in missing)
                and missing == sorted(set(missing)), "invalid Control eager-symbol inventory")
        require(type(values) is list and len(values) == len(expected), "wrong scientific sample shape")
        with localcontext() as ctx:
            ctx.prec = 60
            maximum = max(abs(number(v)-e) for v, e in zip(values, expected, strict=True))
        certified[name] = {"status": "verified" if maximum <= D("1e-12") else "numeric_mismatch",
                           "max_abs_error": str(maximum), "origins": origins, "calls": calls,
                           "missing_control_symbols": missing}
    return {"scope": "public-v59-Scipy-dependency-probe-only",
            "all_dependencies_verified": all(r["status"] == "verified" and not r["missing_control_symbols"]
                                             for r in certified.values()),
            "checks": certified, "control_case_passed": False, "legacy_scientific_cases_added": 0,
            "sites_calls": 0}


if __name__ == "__main__":
    try:
        print(json.dumps(verify(sys.stdin.buffer.read(MAX_BYTES+1)), sort_keys=True, separators=(",", ":")))
    except ValueError as exc:
        print(f"invalid Control dependency receipt: {exc}", file=sys.stderr)
        raise SystemExit(1)
