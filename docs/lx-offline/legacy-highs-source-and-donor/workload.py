"""Two fixed legacy HiGHS models. Alternate donor has no highspy package."""
import json
from math import isinf
import sys
import scipy
from scipy.optimize import linprog

if sys.platform=="wasi":
    from scipy.optimize._highspy import _core as hi
    Highs=hi._Highs
    interface="SciPy-vendored-native-core"
else:
    import highspy as hi
    Highs=hi.Highs
    interface="independent-highspy-package"

def one(cost):
    m=Highs()
    ok=hi.HighsStatus.kOk
    if m.setOptionValue("output_flag",False)!=ok:
        raise ValueError("cannot silence fixed solver output")
    if m.addVar(0,10)!=ok or m.changeColCost(0,cost)!=ok:
        raise ValueError("column was not registered")
    if m.addRow(2,hi.kHighsInf,1,[0],[1.])!=ok:
        raise ValueError("row was not registered")
    lp=m.getLp()
    bounds=[float(lp.col_lower_[0]),float(lp.col_upper_[0])]
    row_upper=float(lp.row_upper_[0])
    row_lower=float(lp.row_lower_[0])
    c=float(lp.col_cost_[0])
    a=float(lp.a_matrix_.value_[0])
    if bounds!=[0.0,10.0] or row_lower!=2.0 or not isinf(row_upper) or row_upper<0 or c!=cost or a!=1:
        raise ValueError("different model read back")
    if m.run()!=ok or m.getModelStatus()!=hi.HighsModelStatus.kOptimal:
        raise ValueError("not solved")
    return {"bounds":bounds,"row_lower":row_lower,"row_upper":"+inf",
            "row_coefficient":a,"cost":c,"x":float(m.getSolution().col_value[0]),
            "objective":float(m.getObjectiveValue()),"version":m.version()}

old=one(1)
counter=one(-1)
r=linprog([1,2],A_ub=[[-1,-1]],b_ub=[-3],bounds=(0,None),method="highs")
q={"schema":1,"case":"highs-old-and-counter","platform":sys.platform,
   "interface":interface,"scipy":scipy.__version__,
   "original_first":old,"negative_cost_counter":counter,
   "original_scipy":{"status":int(r.status),"success":bool(r.success),"x":r.x.tolist(),
                     "objective":float(r.fun)}}
print(json.dumps(q,separators=(",",":"),sort_keys=True,allow_nan=False))
