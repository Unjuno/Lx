import json,sys,traceback
sys.path.insert(0,"/work/project.zip")
print(json.dumps({"start":"shap"}),flush=True)
try:
    import shap
    result={"ok":True}
except Exception as e:
    result={"ok":False,"kind":type(e).__name__,"module":getattr(e,"name",None),"frames":[[f.filename,f.lineno] for f in traceback.extract_tb(e.__traceback__)[-3:]]}
print(json.dumps({"shap":result}),flush=True)
from slicer import Slicer,Alias,Obj
data=Slicer(Obj([[11,12],[21,22],[31,32]], [0,1]), label=Alias(["a","b","c"],0))
print(json.dumps({"slicer":data["b",:].o}),flush=True)
