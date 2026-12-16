"""Host-only control for the same numeric-job interface and observer."""
from pathlib import Path
import base64
import copy
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
from sklearn.cluster import HDBSCAN
from sklearn.metrics import adjusted_rand_score
from dense_profile import embed
from extract_kernels import extract
from user_input import decode
from verify_user_wasi import observe

root = Path(sys.argv[1])
pins = json.loads((HERE / "umap-057-pins.json").read_bytes())
kernels = {}
exec(compile(extract(root,pins), "upstream_serial", "exec"),kernels)
fixture = (HERE / "job-example.json").read_bytes()
job = decode(fixture)
z,g = embed(job["points"],kernels,1.7502249632754288,0.8420553925106006)
c = HDBSCAN(min_cluster_size=8,min_samples=5,algorithm="brute",copy=True,n_jobs=1).fit(z)
out = dict(shape=list(z.shape),edges=len(g[0]),labels=c.labels_.tolist(),
           probabilities=base64.b64encode(c.probabilities_.astype("<f8").tobytes()).decode(),
           embedding=base64.b64encode(z.astype("<f4").tobytes()).decode(),
           ari=adjusted_rand_score(c.labels_,job["truth"]))
verified = observe(fixture,json.dumps(out).encode(),True)
unlabeled = dict(job)
unlabeled.pop("truth")
assert observe(json.dumps(unlabeled).encode(),
               json.dumps(dict(out,ari=None)).encode())["ari"] is None
bad = [b'{"points":[],"points":[]}',b'x'*65537]
for k,v in [("python","import os"),("truth",[1]),("min_samples",60),
            ("min_cluster_size",4),("min_samples",True)]:
    bad.append(json.dumps(dict(job,**{k:v})).encode())
for value in (float("nan"),float("inf"),10001,True):
    x = copy.deepcopy(job)
    x["points"][0][0] = value
    bad.append(json.dumps(x).encode())
x=copy.deepcopy(job)
x["points"][0]=x["points"][1].copy()
x["points"][0][0]+=1e-12
bad.append(json.dumps(x).encode())
for case in bad:
    try:
        decode(case)
    except ValueError:
        continue
    raise AssertionError("accepted malformed input")
print(json.dumps(dict(scope="host_numeric_job_controls", guest_count=0, hosted=False,
                      optional_truth=True,malformed_rejects=len(bad),**verified)))
