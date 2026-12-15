import hashlib,json,struct,sys
sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else "/work/project.zip")
import fsspec
from fsspec.implementations.memory import MemoryFileSystem

def ranged(fs,name,start,end,n):
    if not (type(start) is int and type(end) is int and 0 <= start < end <= n and start%4 == end%4 == 0):
        raise ValueError("invalid int32 interval")
    return list(struct.unpack("<"+"i"*((end-start)//4),fs.cat_file(name,start=start,end=end)))

fs=fsspec.filesystem("memory")
assert type(fs) is MemoryFileSystem
key="memory:///lx/tile.bin"
wire=struct.pack("<6i",-2,3,7,11,-5,13)
fs.pipe_file(key,wire)
tile=ranged(fs,key,0,24,24)
cross=ranged(fs,key,8,20,24)
with fs.open(key,"rb") as handle:
    assert handle.seek(12)==12
    row=list(struct.unpack("<3i",handle.read(12)))
    eof=handle.read()==b""
rejected=[]
for tag,a,b in (("negative",-4,8),("empty",4,4),("unaligned",1,8),("past_end",4,28),("boolean",False,8)):
    try:ranged(fs,key,a,b,24)
    except ValueError:rejected.append(tag)
    else:raise AssertionError(tag)
try:fs.cat_file("memory:///lx/not-present.bin",start=0,end=4)
except FileNotFoundError:rejected.append("missing_file")
else:raise AssertionError("missing_file")
print(json.dumps(dict(tile=tile,cross=cross,row=row,count=len(tile),total=sum(tile),row_total=sum(row),
                      mean_ratio=[sum(tile),len(tile)],eof=eof,rejected=rejected,
                      sha256=hashlib.sha256(wire).hexdigest()),sort_keys=True))
