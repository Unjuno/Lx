import hashlib,json,sys
from pathlib import Path
from zipfile import ZipFile,ZipInfo
import profile

def sha(b): return hashlib.sha256(b).hexdigest()
def build(model,dst,request):
    raw=model.read_bytes()
    mode=profile.select(raw)
    contents={n:Path(__file__).with_name(n).read_bytes() for n in ("main.py","profile.py","user_model.py","bipartite.py")}
    contents["model.json"]=raw
    with ZipFile(dst,"x") as f:
        for n,b in sorted(contents.items()):
            item=ZipInfo(n,(1980,1,1,0,0,0))
            item.create_system=3
            item.external_attr=0o100444<<16
            f.writestr(item,b)
    return {"mode":mode,"model_sha256":sha(raw),"request":{"request_id":request,"project_id":sha(dst.read_bytes()),"entry_module":"main","argv":[sha(raw)]}}
if __name__=="__main__":
    print(json.dumps(build(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]),sort_keys=True))
