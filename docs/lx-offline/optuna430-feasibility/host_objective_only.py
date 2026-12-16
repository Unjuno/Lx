"""Validate the objective only; intentionally does not import Optuna."""
from itertools import product
import json
import sklearn
from sklearn.linear_model import Ridge
from objective import DATA,score,finish
from oracle import check_numbers
space=DATA["space"]
a=[[d,p,score(Ridge,DATA,d,p)] for d,p in product(space["degree"],space["alpha"])]
d,p,_=min(a,key=lambda z:z[2])
test=check_numbers({"trials":a,"selected":[d,p],**finish(Ridge,DATA,d,p)})
print(json.dumps({"scope":"host_ridge_objective_only","host_sklearn":sklearn.__version__,"optuna_executed":False,"guest_count":0,"independent":test},sort_keys=True))
