"""Independent rational file parser and finite-volume reference, no ASE/NumPy."""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from pathlib import Path
import json,sys

def parse(src):
    lines=src.splitlines()
    assert lines[1]=="OUTER LOOP: X, MIDDLE LOOP: Y, INNER LOOP: Z"
    n,*origin=lines[2].split(); n=int(n)
    nx,ny,nz=(line.split() for line in lines[3:6])
    shape=tuple(int(line[0]) for line in (nx,ny,nz))
    spacing=tuple(tuple(F(x) for x in line[1:]) for line in (nx,ny,nz))
    atoms=[tuple([int(t[0]),*map(F,t[1:])]) for t in (line.split() for line in lines[6:6+n])]
    flat=[F(v) for line in lines[6+n:] for v in line.split()]
    indices=list(product(*(range(i) for i in shape)))
    assert len(indices)==len(flat)
    return (tuple(map(F,origin)),shape,spacing,atoms,dict(zip(indices,flat,strict=True)))

def verify(raw,observed):
    origin,shape,spacing,atoms,a=parse(raw.decode("ascii"))
    o2,s2,step2,m2,b=parse(observed["cube"])
    assert shape==(4,4,3) and s2==(2,2,3)
    assert origin==o2 and m2==atoms and [a[0] for a in atoms]==[8,1]
    assert step2==tuple(tuple(v*k for v in row) for row,k in zip(spacing,(2,2,1),strict=True))
    for i,j,k in b:
        assert b[i,j,k]==sum(a[2*i+di,2*j+dj,k] for di,dj in product(range(2),repeat=2))/4
    voxel=spacing[0][0]*spacing[1][1]*spacing[2][2]
    assert voxel==F(3,16) and sum(a.values())*voxel==sum(b.values())*4*voxel
    integral=sum(a.values())*voxel
    assert abs(F(observed["sum_electrons"])-integral)<=F(1,10**12)
    assert observed["input_shape"]==list(shape) and observed["output_shape"]==list(s2) and observed["ase"]=="3.25.0"
    result=observed["cube"].encode()
    assert (sha256(raw).hexdigest(),sha256(result).hexdigest())==(observed["input_sha256"],observed["output_sha256"])
    return dict(output_sha256=sha256(result).hexdigest(),bytes=len(result),shape=list(s2),input_values=len(a),output_values=len(b),
                atom_numbers=[8,1],output_density_32ths=[int(v*32) for v in b.values()],voxel_volume_bohr3=str(voxel),
                same_integral_electrons=str(integral),origin_bohr=list(map(str,origin)),output_voxels_bohr=[list(map(str,row)) for row in step2])
if __name__=="__main__":
    print(json.dumps(verify(Path("source.txt").read_bytes(),json.load(sys.stdin)),sort_keys=True))
