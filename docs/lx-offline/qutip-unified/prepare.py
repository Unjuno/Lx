"""Build a single read-only LX runner request; does not execute or deploy."""
import hashlib
import json
from pathlib import Path
import sys
from profile import select

PINS={
 "profile.py":"5a0e407d95324681c57eaf8ae808368aff288dd6a076bade507650130b45136d",
 "user_model.py":"f8c144aadd3a7762338e25020fd8f00b79225a3409adc9c7bf0a0fab9352ee9c",
 "bipartite.py":"04c5e0ba91a0cec5b85d544c7f173e1c01fba02058a9261b279f4aa2b14139fb",
}
def fixed(file):
    b=Path(__file__).with_name(file).read_bytes()
    if hashlib.sha256(b).hexdigest()!=PINS[file]:
        raise ValueError("unrecognized trusted source")
    return b.decode()
def request(raw):
    select(raw)
    source=fixed("profile.py")+"\n_adapters={}\n"
    for key,file in (("dynamics","user_model.py"),("bipartite","bipartite.py")):
        source+=f"_adapters[{key!r}]={{}}\nexec({fixed(file)!r},_adapters[{key!r}])\n"
    source+="dispatch(_adapters)\n"
    if len(source.encode())>16384:
        raise ValueError("trusted source exceeds LX code cap")
    return {"code":source,"options":{"fuel":650000000,"workspaceFiles":[{"name":"model.json","content":raw.decode()}]}}
if __name__=="__main__":
    with open(sys.argv[1],"rb") as f:
        print(json.dumps(request(f.read(8193)),ensure_ascii=True))
