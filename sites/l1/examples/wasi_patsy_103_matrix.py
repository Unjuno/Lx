import json, sys
from patsy import dmatrix
import patsy, packaging
assert patsy.__version__ == '1.0.3' and packaging.__version__ == '26.4'
if sys.platform == 'wasi':
    assert all(mod.__file__.startswith('/work/dependency-') for mod in (patsy, packaging))
m=dmatrix('1+x',{'x':[1.,2.,3.]})
assert m.shape==(3,2)
assert m.design_info.column_names==['Intercept','x']
out={'columns':m.design_info.column_names,'matrix':m.tolist()}
assert out['matrix']==[[1.,1.],[1.,2.],[1.,3.]]
sys.stdout.write(json.dumps(out,sort_keys=True,separators=(',',':')))
