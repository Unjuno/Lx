from fractions import Fraction as F
import json
leaves=[(1,{0:0}),(3,{0:1,1:0}),(7,{0:1,1:1})]
def worth(row, known):
    return sum(F(value,2**sum(i not in known for i in path)) for value,path in leaves if all(i not in known or row[i]==x for i,x in path.items()))
result=[]
for row in [(0,0),(0,1),(1,0),(1,1)]:
    b=worth(row,set()); x=worth(row,{0}); y=worth(row,{1}); f=worth(row,{0,1})
    phi=[(x-b+f-y)/2,(y-b+f-x)/2]
    assert sum(phi)+b==f
    result.append(dict(base=float(b),phi=list(map(float,phi)),prediction=float(f)))
print(json.dumps(result))
