import hashlib, json, sys
from pathlib import Path
import numpy as np
from sklearn.manifold import trustworthiness

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

d=Path(__file__).resolve().parent
folder=Path(sys.argv[1])
start=json.loads((folder/'started.json').read_bytes())
end=json.loads((folder/'terminal.json').read_bytes())
assert all(end[k]==v for k,v in start.items())
assert end['scope']=='local_wasi_pair_A_bounded_umap_source_fit'
assert end['hosted'] is False and end['fresh_guest_count']==1
assert end['project_sha256']=='cda29d7270b2a22a92e03e8a00e715c378bf51e040bf1cebe3911b079c8192c6'
assert end['fixed_sha256']==sha((d/'fixed.py').read_bytes())
assert end['runner_sha256']==sha((d/'run.mjs').read_bytes())
r=end['result']
assert r['exit_code']==0 and r['stderr']=='' and r['termination'] is None
assert 0<r['fuel_used']<=end['fuel_cap']==650_000_000
data=r['stdout'].encode()
assert (len(data),sha(data))==(end['stdout_bytes'],end['stdout_sha256'])
raw=(d/'reference.json').read_bytes()
assert sha(raw)=='8242ce552d7c47b601f8e3bc74329b063986fe56e8c4f937ec162ce0ba00b933'
ref=json.loads(raw)
out=json.loads(data)
assert out.keys()==ref.keys()
assert out['input_sha256']==ref['input_sha256']
assert out['edges']==ref['edges']==116
assert out['initial_trustworthiness']==ref['initial_trustworthiness']
y=np.asarray(out['embedding'])
assert y.shape==(24,2) and np.isfinite(y).all()
rng=np.random.default_rng(15)
x=np.repeat(np.array([[-6.,0,0,0],[6.,0,0,0],[0,8.,0,0]]),8,axis=0)
x+=rng.normal(0,.12,x.shape)
assert sha(x.astype('<f8').tobytes())==out['input_sha256']
score=trustworthiness(x,y,n_neighbors=4)
assert score>=.95 and score>out['initial_trustworthiness']
assert abs(score-out['final_trustworthiness'])<1e-12
delta=np.max(np.abs(y-np.asarray(ref['embedding'])))
print(json.dumps({'quality_pass':True,'trustworthiness':score,
                  'max_host_coordinate_difference':float(delta),
                  'byte_identical_to_host':data==raw}))
