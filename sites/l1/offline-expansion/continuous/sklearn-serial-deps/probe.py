import os
import sys
os.environ["JOBLIB_MULTIPROCESSING"]="0"
sys.path.insert(0,"/work/project.zip" if sys.platform=="wasi" else sys.argv[1])

import joblib
import joblib._multiprocessing_helpers as helpers
assert joblib.__version__=="1.5.3" and helpers.mp is None
assert ".zip/joblib/" in joblib.__file__
data=joblib.Parallel(n_jobs=1)(joblib.delayed(pow)(x,2) for x in (2,3,5))
assert data==[4,9,25]

import threadpoolctl
assert threadpoolctl.__version__=="3.6.0"
assert ".zip/" in threadpoolctl.__file__
print("PASS: official joblib serial [4, 9, 25]; threadpoolctl import only")
