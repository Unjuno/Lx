"""Legacy square and fixed rectangular ties through real Munkres compute."""
import json
import sys
from itertools import combinations, permutations
from zipimport import zipimporter
import munkres
from munkres import Munkres

assert munkres.__version__ == "1.1.4"
assert isinstance(munkres.__loader__,zipimporter) and munkres.__loader__.archive == DEPENDENCY

square = ((9,2,7),(6,4,3),(5,8,1))
wide = ((4,1,3),(2,0,5))
tall = tuple(zip(*wide))

def oracle(matrix):
    nrows,ncols = len(matrix),len(matrix[0])
    k = min(nrows,ncols)
    candidates = {}
    for row_indices in combinations(range(nrows),k):
        for col_indices in permutations(range(ncols),k):
            matching = tuple(zip(row_indices,col_indices))
            candidates[matching] = sum(matrix[i][j] for i,j in matching)
    minimum = min(candidates.values())
    return minimum, sorted(m for m,cost in candidates.items() if cost == minimum)

out = {}
for name,matrix in (("square",square),("wide",wide),("tall",tall)):
    optimum,ties = oracle(matrix)
    source = [list(r) for r in matrix]
    answer = tuple(sorted(Munkres().compute(source)))
    again = tuple(sorted(Munkres().compute([list(r) for r in matrix])))
    assert tuple(map(tuple,source)) == matrix
    assert answer == again and answer in ties
    assert len(answer) == min(len(matrix),len(matrix[0]))
    cost = sum(matrix[i][j] for i,j in answer)
    assert cost == optimum
    out[name] = {"assignment":answer,"cost":cost,"optimal_assignments":ties}
assert (out["square"]["cost"],len(out["square"]["optimal_assignments"])) == (9,1)
assert (out["wide"]["cost"],len(out["wide"]["optimal_assignments"])) == (3,2)
assert (out["tall"]["cost"],len(out["tall"]["optimal_assignments"])) == (3,2)
sys.stdout.write(json.dumps({"munkres":munkres.__version__,"cases":out},
                            sort_keys=True,separators=(",",":")))
