"""Unmodified desktop SciPy ARFF interoperability, separate from integer oracle."""
from base64 import b64decode
from hashlib import sha256
from io import StringIO
import json,sys
from scipy.io import arff
import numpy as np

item=json.load(sys.stdin)
binary=b64decode(item["arff_base64"],validate=True)
a, meta=arff.loadarff(StringIO(binary.decode("ascii")))
assert meta.name=="instrument_validation_summary"
assert meta.names()==["split","label","rows","valid","missing","total","squared_total"]
assert meta['split']==("nominal",("probe","train")) and meta['label']==("nominal",("fault","nominal","calibration"))
assert len(a)==8 and [i.decode() for i in a["label"]]==["fault","nominal","calibration","?"]*2
p={"types":meta.types(),"count":a["rows"].astype(int).tolist(),"total":[None if np.isnan(x) else int(x) for x in a["total"]],
   "sha256":sha256(binary).hexdigest(),"parser":arff.loadarff.__module__}
print(json.dumps(p,sort_keys=True))
