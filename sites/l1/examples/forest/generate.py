import json,math,hashlib,struct,sys,zlib,base64,numpy as np,sklearn
from sklearn.ensemble import RandomForestRegressor
rng=np.random.default_rng(7)
X=rng.normal(size=(128,3));y=4*X[:,0]+.2*X[:,1]
m=RandomForestRegressor(n_estimators=24,max_depth=5,random_state=7,n_jobs=1).fit(X,y)
F=3
trees=[]
for est in m.estimators_:
 t=est.tree_
 trees.append((t.children_left,t.children_right,t.feature,t.threshold,t.value[:,0,0],t.weighted_n_node_samples))
def evalt(t,x,mask,i=0):
 l,r,f,s,v,c=t
 if l[i]<0:return float(v[i])
 if mask&(1<<f[i]):return evalt(t,x,mask,int(l[i] if x[f[i]]<=s[i] else r[i]))
 j,k=int(l[i]),int(r[i])
 return (float(c[j])*evalt(t,x,mask,j)+float(c[k])*evalt(t,x,mask,k))/float(c[i])
G=[[sum(evalt(t,x,k) for t in trees)/len(trees) for k in range(1<<F)] for x in X[:16].astype(np.float32)]
phi=np.array([[sum((g[k|(1<<f)]-g[k])*math.factorial(k.bit_count())*math.factorial(F-k.bit_count()-1)/math.factorial(F) for k in range(1<<F) if not k&(1<<f)) for f in range(F)] for g in G])
expected=np.array([2.452774808091262,0.01460900443477309,0.008700004797192025])
importance=np.mean(np.abs(phi),axis=0)
pred=m.predict(X[:16]); gfull=np.array(G)[:,-1];base=np.array(G)[:,0]
pack=bytearray(struct.pack('<H',len(trees)))
for t in trees:
 n=len(t[0]);pack+=struct.pack('<H',n)
 for l,r,f,s,v,c in zip(*t): pack+=struct.pack('<hhbddH',l,r,f,s,v,int(c))
payload=bytes(pack)+X[:16].astype('<f4').tobytes()
h=lambda b:hashlib.sha256(b).hexdigest()
out=dict(scope='host_actual_forest_exact_three_feature_cover_coalition',numpy=np.__version__,sklearn=sklearn.__version__,
 shape=list(phi.shape),importance=importance.tolist(),historical_max_abs_delta=float(np.max(np.abs(importance-expected))),
 additivity_error=float(np.max(np.abs(base+phi.sum(axis=1)-pred))),prediction_error=float(np.max(np.abs(gfull-pred))),
 baseline=float(base[0]),node_count=sum(len(t[0]) for t in trees),forest_sha256=h(pack),
 raw_bytes=len(payload),zlib_bytes=len(zlib.compress(payload,9)),train_x_sha256=h(X.astype('<f8').tobytes()),
 explanation_f64_sha256=h(phi.astype('<f8').tobytes()),top_feature=int(importance.argmax()))
assert h(payload) == '83e355f388147f68dd7aaf7d0d90fd2ae656ccfc211be8078dc1fdec198fdd54'
assert h(pack) == 'a686eaa63f767787fe442c383ea201a40cf1e2dd5957baacce28057653312342'
if sys.argv[1:] == ['--wire']:
 print(json.dumps({'payload':base64.b64encode(payload).decode(),'expected':{**out,
  'payload_sha256':h(payload),'phi':phi.tolist(),'sklearn_pred':pred.tolist(),
  'path_dependent_pred':gfull.tolist(),'absolute_tolerance':2e-12}},separators=(',',':')))
elif not sys.argv[1:]:
 print(json.dumps(out))
else:
 sys.exit('usage: generate.py [--wire]')
