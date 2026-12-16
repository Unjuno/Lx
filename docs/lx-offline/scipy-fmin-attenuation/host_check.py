"""Host-only behavior control, with a separate exact archived-source audit."""
from pathlib import Path
from zipfile import ZipFile
from gzip import GzipFile
from io import BytesIO
from hashlib import sha256
import json,sys
import scipy
from scipy.optimize import fmin
from attenuation_eval import evaluate
from oracle import audit
data=json.loads(Path(__file__).with_name("fixture.json").read_bytes())
with GzipFile(sys.argv[1]) as gz:
    archive=gz.read()
assert sha256(archive).hexdigest()=="b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1"
with ZipFile(BytesIO(archive)) as z:
    source=z.read("scipy/optimize/_optimize.py")
assert sha256(source).hexdigest()=="f5ad5bc0ec01d9f0adafad622631a59ab8efc90019f41efbbef19c8b2feaf430"
out=evaluate(fmin,data)
print(json.dumps(dict(scope="host_scipy_objective_and_archive_pins_only",host_scipy=scipy.__version__,
        observed_runs=out,independent=audit(out),guest_count=0),sort_keys=True))
