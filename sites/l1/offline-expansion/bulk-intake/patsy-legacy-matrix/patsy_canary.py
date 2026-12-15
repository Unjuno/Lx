"""Patsy 1.0.2: original LX canary plus fixed mixed missing-row fixture."""
import json
import sys
from zipimport import zipimporter

import numpy as np
import patsy
from patsy import PatsyError, dmatrices, dmatrix

assert patsy.__version__ == "1.0.2"
assert isinstance(patsy.__loader__, zipimporter)
assert patsy.__loader__.archive == DEPENDENCY
assert np.__version__ == "2.5.4"

legacy = dmatrix("1+x", {"x":[1.,2.,3.]})
assert legacy.design_info.column_names == ["Intercept","x"]
assert legacy.tolist() == [[1.,1.],[1.,2.],[1.,3.]]

data = {"y":[2.,3.,4.,float("nan"),7.,9.],
        "x":[1.,2.,float("nan"),4.,5.,6.],
        "group":["A","B","A","B","A",None]}
formula = "y ~ 1 + x + C(group)"
y, x = dmatrices(formula, data)
dropped_y, dropped_x = dmatrices(formula, data, NA_action="drop")
assert np.array_equal(y, dropped_y) and np.array_equal(x, dropped_x)
assert y.design_info.column_names == ["y"]
assert x.design_info.column_names == ["Intercept","C(group)[T.B]","x"]
assert y.tolist() == [[2.],[3.],[7.]]
assert x.tolist() == [[1.,0.,1.],[1.,1.,2.],[1.,0.,5.]]
try:
    dmatrices(formula, data, NA_action="raise")
except PatsyError as exc:
    assert "missing values" in str(exc)
else:
    raise AssertionError("NA_action='raise' silently accepted missing rows")

out = {"legacy":{"columns":legacy.design_info.column_names,"matrix":legacy.tolist()},
       "response":{"columns":y.design_info.column_names,"matrix":y.tolist()},
       "design":{"columns":x.design_info.column_names,"matrix":x.tolist()},
       "drop_count":len(data["y"])-len(y),
       "na_raise":"PatsyError","patsy":patsy.__version__,"numpy":np.__version__}
sys.stdout.write(json.dumps(out,sort_keys=True,separators=(",",":")))
