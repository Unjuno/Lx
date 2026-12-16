from pathlib import Path
def make(offset=0):
    header=["LX conservative density grid","OUTER LOOP: X, MIDDLE LOOP: Y, INNER LOOP: Z",
            "2 0.125 -0.25 0.5","4 0.5 0.125 0","4 0 0.75 0.125","3 0 0 0.5",
            "8 0 0.125 0.375 0.625","1 0 0.75 0.5 1.25"]
    values=[0 if (i,j,k)==(0,0,0) else (8+2*i+3*j+4*k+((i^j)&1)+offset)/8 for i in range(4) for j in range(4) for k in range(3)]
    lines=[" ".join("%.6f"%x for x in values[p:p+6]) for p in range(0,len(values),6)]
    return ("\n".join(header+lines)+"\n").encode("ascii")
if __name__=="__main__":Path("source.txt").write_bytes(make())
