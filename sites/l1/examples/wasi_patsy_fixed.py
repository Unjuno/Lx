import json, sys
from patsy import dmatrix
import patsy
assert patsy.__version__ == '1.0.2'
if sys.platform == 'wasi':
    assert patsy.__file__.startswith('/work/dependency-')
m=dmatrix('1+x',{'x':[1.,2.,3.]})
assert m.shape==(3,2)
assert m.design_info.column_names==['Intercept','x']
out={'columns':m.design_info.column_names,'matrix':m.tolist()}
assert out['matrix']==[[1.,1.],[1.,2.],[1.,3.]]
sys.stdout.write(json.dumps(out,sort_keys=True,separators=(',',':')))
