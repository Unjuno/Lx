import json
from bisect import bisect_left,bisect_right,insort
from sortedcontainers import SortedList,SortedDict,SortedSet

# Discrete arrival times (entirely synthetic) with duplicate observations.
data=[7,1,9,4,4,16,2,11,6,4,0,9,13]
series=SortedList()
oracle=[]
for x in data:
    series.add(x);insort(oracle,x)
for lost in (4,9):
    series.remove(lost);oracle.remove(lost)
assert list(series)==oracle
window=list(series.irange(4,11,inclusive=(True,False)))
assert window==oracle[bisect_left(oracle,4):bisect_left(oracle,11)]==[4,4,6,7,9]
assert series.bisect_right(4)==bisect_right(oracle,4)==5
median=series[len(series)//2]
assert median==oracle[len(oracle)//2]==6
index=SortedDict({x:data.count(x) for x in data})
found=[(i,index[i]) for i in index.irange(4,11)]
assert found==[(4,3),(6,1),(7,1),(9,2),(11,1)]
stops=SortedSet(data);stops.discard(0)
assert list(stops)==sorted(set(data)-{0}) and stops[0]==1
print(json.dumps(dict(window=window,median=median,upper_rank_4=series.bisect_right(4),
   key_counts=found,unique_after_drop=len(stops)),sort_keys=True,separators=(',',':')))
