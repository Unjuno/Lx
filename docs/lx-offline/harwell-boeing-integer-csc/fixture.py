"""Independent fixed-field integer assembled Harwell–Boeing fixture."""
from pathlib import Path

def fixture(cols=(( (1,6),(5,-2)),(),((2,0),(3,7)),((1,-6),(4,9)),((2,-4),(5,2)),())):
    ptr=[1]; rows=[]; vals=[]
    for col in cols:
        for r,v in col: rows.append(r); vals.append(v)
        ptr.append(len(rows)+1)
    def block(a):
        return ["".join(f"{n:4d}" for n in a[i:i+4]) for i in range(0,len(a),4)]
    blocks=[block(x) for x in [ptr,rows,vals]]
    l=[len(x) for x in blocks]
    lines=[f"{'Rectangular station calibration':72s}{'LXHBCSC1':8s}",
           "".join(f"{n:14d}" for n in [sum(l),*l,0]),
           "IUA"+11*" "+"".join(f"{n:14d}" for n in [5,len(cols),len(vals),0]),
           "(4I4)           (4I4)           (4I4)"]
    for b in blocks: lines.extend(b)
    return ("\n".join(lines)+"\n").encode("ascii")

if __name__=="__main__":
    Path("input.hb").write_bytes(fixture())
