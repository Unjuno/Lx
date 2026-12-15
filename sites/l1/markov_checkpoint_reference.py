from fractions import Fraction
from hashlib import sha256
import json,struct
K=b"LX-Markov-v1|den=8|P=5,2,1;2,4,2;1,2,5"
P=[list(map(lambda x:Fraction(x,8),c)) for c in [[5,2,1],[2,4,2],[1,2,5]]]
v=[Fraction(1),Fraction(0),Fraction(0)]
ref={}
for n in range(1,49):
 v=[sum(a*b for a,b in zip(v,column)) for column in zip(*P)]
 assert sum(v)==1 and min(v)>=0
 if n in (24,48):
  w=[x*8**n for x in v]
  assert all(x.denominator==1 for x in w)
  raw=struct.pack('!8sH32s',b"LXMKv1\0\0",n,sha256(K).digest())+b"".join(x.numerator.to_bytes(19,'big') for x in w)
  assert len(raw)==99
  ref[n]={"sha256":sha256(raw).hexdigest(),"numerators":[str(x.numerator) for x in w]}
print(json.dumps(ref,separators=(',',':')))
