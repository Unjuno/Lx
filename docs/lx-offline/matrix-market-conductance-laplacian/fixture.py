"""Write Matrix Market sample from independent plain-text integers."""
from pathlib import Path

ROWS=[(2,1,3),(3,1,4),(3,2,6),(4,1,5),(4,3,10),(4,3,13),(6,5,18),(7,6,1),(3,1,2)]
def make(n=8, edge=ROWS):
    first="%%MatrixMarket matrix coordinate integer symmetric\n"
    return (first+"% weights=conductance-mS\n"+f"{n} {n} {len(edge)}\n"
            +"".join(f"{a} {b} {w}\n" for a,b,w in edge)).encode("ascii")
if __name__=="__main__":
    Path("input.mtx").write_bytes(make())
