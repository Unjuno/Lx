"""The original no-input Linux SymPy interval fixture, in an LX project."""
import json
import sympy as s

x = s.Symbol("x")
value = s.integrate(x * x, (x, 0, 1))
if not value.is_Rational or value != s.Rational(1, 3):
    raise ValueError("original exact integral mismatch")
print(json.dumps({
    "schema": 1, "case": "sympy", "sympy": s.__version__,
    "integral": {"numerator": int(value.p), "denominator": int(value.q)},
}, sort_keys=True, separators=(",", ":")))
