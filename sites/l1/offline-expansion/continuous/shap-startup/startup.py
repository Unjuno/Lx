import json, sys
sys.path.insert(0, "/work/project.zip")
for name in ("shap", "scipy.cluster", "scipy.spatial", "slicer", "numba", "llvmlite", "tqdm"):
    print(json.dumps({"start":name}),flush=True)
    try:
        __import__(name)
        result={"ok":True}
    except Exception as e:
        result={"ok":False,"kind":type(e).__name__,"module":getattr(e,"name",None),"message":str(e)[:120]}
    print(json.dumps({name:result}),flush=True)
