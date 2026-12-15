"""Offline exact SymPy and 80-significant-digit arithmetic canary."""
import json
from math import isqrt
from zipimport import zipimporter

import mpmath
import sympy as s

for package in (s, mpmath):
    assert isinstance(package.__loader__, zipimporter)
    assert package.__loader__.archive == "/usr/local/lib/python315.zip"
assert (s.__version__, mpmath.__version__) == ("1.14.0", "1.3.0")

x = s.Symbol("x")
poly = x**4 - 5*x**2 + 4
factor = s.factor(poly)
assert factor == (x-2)*(x-1)*(x+1)*(x+2)
assert s.expand(factor - poly) == 0
integral = s.integrate((x+1)*(x**2+1), (x, 0, 1))
assert integral == s.Rational(25, 12)

# sqrt(2) has one integral digit: 80 significant digits => 79 decimals.
# The midpoint test is exact integer arithmetic rather than another evalf.
scale = 10**79
lower = isqrt(2*scale**2)
assert lower**2 <= 2*scale**2 < (lower+1)**2
rounded = lower + ((2*lower+1)**2 < 8*scale**2)
digits = str(rounded)
oracle = digits[0] + "." + digits[1:]
evaluated = str(s.sqrt(2).evalf(80))
assert evaluated == oracle and len(digits) == 80
print(json.dumps({"factor":str(factor),"integral":str(integral),
                  "mpmath":mpmath.__version__,"sqrt2_80":evaluated,
                  "sympy":s.__version__},sort_keys=True,separators=(",",":")))
