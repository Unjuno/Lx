import json
from io import BytesIO
from pathlib import Path
import sys
from types import ModuleType
from zipfile import ZipFile
import sklearn
from oracle import FIXTURE,audit
from stream_eval import evaluate
from attest import audit_bytes
with ZipFile(sys.argv[1]) as z:
    original=z.read("sklearn/naive_bayes.py")
audit_bytes(Path(__file__).with_name("upstream"),original)
m=ModuleType("sklearn.naive_bayes")
m.__package__="sklearn"
exec(compile(original,"<attested upstream class>","exec"),m.__dict__)
stream=b"".join((json.dumps(r,separators=(",",":"))+"\n").encode() for r in FIXTURE["rows"])
out=evaluate(m.GaussianNB,{k:v for k,v in FIXTURE.items() if k!="rows"},lambda:BytesIO(stream))
size=len(json.dumps(out,separators=(",",":")).encode())+1
assert size<4000
print(json.dumps(dict(host_support_sklearn=sklearn.__version__,model_sources="1.6.1",stdout_bytes=size,
                       independent=audit(out)),sort_keys=True))
