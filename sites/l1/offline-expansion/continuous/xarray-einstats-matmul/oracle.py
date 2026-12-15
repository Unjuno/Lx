import json,sys
from pathlib import Path
left=[[[2,1],[-1,4]],[[0,3],[5,-2]]]
columns=[[3,1],[-2,5]]
out=[[[sum(x*y for x,y in zip(row,col)) for col in columns] for row in block] for block in left]
expected={"dims":["run","sensor","parameter"],"coords":{"run":["r2","r1"],"sensor":["north","south"],
 "parameter":["offset","slope"]},"values":out,"selected":-20,
 "rejected":["wrong_arity","misaligned_labels","missing_channel"]}
assert out==[[[7,1],[1,22]],[[3,15],[13,-20]]]
if len(sys.argv)>1:
    got=json.loads(Path(sys.argv[1]).read_bytes())
    if "stdout" in got:
        assert got["exit_code"]==0 and got["termination"] is None and not got["stderr"]
        got=json.loads(got["stdout"])
    assert got==expected
print(json.dumps(expected,sort_keys=True))
