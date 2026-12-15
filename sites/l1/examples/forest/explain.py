import hashlib,json,math,struct
with open('/work/input-forest.bin','rb') as f:
 blob=f.read(33409)
payload_id=hashlib.sha256(blob).hexdigest()
if len(blob)!=33408 or payload_id!='83e355f388147f68dd7aaf7d0d90fd2ae656ccfc211be8078dc1fdec198fdd54':
 raise ValueError('forest payload identity mismatch')
pos=0
def take(fmt):
 global pos
 s=struct.Struct(fmt)
 ret=s.unpack_from(blob,pos);pos+=s.size
 return ret
(count,)=take('<H')
assert count==24
trees=[]
for _ in range(count):
 (n,)=take('<H')
 assert 1<=n<=63
 t=[take('<hhbddH') for j in range(n)]
 for j,(l,r,f,s,v,w) in enumerate(t):
  assert w>=1 and math.isfinite(v)
  if l<0:
   assert l==r==-1 and f==-2
  else:
   assert j<l<n and j<r<n and l!=r and 0<=f<3 and math.isfinite(s)
   assert t[l][-1]+t[r][-1]==w
 trees.append(t)
forest_id=hashlib.sha256(blob[:pos]).hexdigest()
assert forest_id=='a686eaa63f767787fe442c383ea201a40cf1e2dd5957baacce28057653312342'
X=[take('<fff') for _ in range(16)]
assert pos==len(blob) and all(math.isfinite(v) for x in X for v in x)
def E(t,x,S,i=0):
 l,r,f,s,v,w=t[i]
 if l<0:return v
 if S&(1<<f):return E(t,x,S,l if x[f]<=s else r)
 return (t[l][-1]*E(t,x,S,l)+t[r][-1]*E(t,x,S,r))/w
pred=[];phi=[];deltas=[]
for x in X:
 g=[sum(E(t,x,S) for t in trees)/count for S in range(8)]
 val=[]
 for f in range(3):
  bit=1<<f
  val.append(sum((g[S|bit]-g[S])*math.factorial(S.bit_count())*math.factorial(2-S.bit_count())/6
                 for S in range(8) if not S&bit))
 phi.append(val);pred.append(g[-1]);deltas.append(abs(sum(val)+g[0]-g[-1]))
print(json.dumps({'forest_sha256':forest_id,'payload_sha256':payload_id,
 'phi':phi,'pred':pred,'additivity':max(deltas),'shape':[16,3],'nodes':sum(map(len,trees))},separators=(',',':')))
