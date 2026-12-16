"""Package only exact upstream Patsy files observed in the bounded workload."""
import argparse,base64,csv,hashlib,io,json,re,stat
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
p=argparse.ArgumentParser()
p.add_argument("wheel",type=Path);p.add_argument("manifest",type=Path);p.add_argument("closure",type=Path);p.add_argument("out",type=Path)
a=p.parse_args(); wh=a.wheel.read_bytes()
assert len(wh)==233318 and hashlib.sha256(wh).hexdigest()=="d3dbebe8fd5f46e29912d030b63c6268647b59bf788a99e2af28a30234cf357c"
m=json.loads(a.manifest.read_bytes());assert m["commit"]=="175b151b3360fc38cf165189f01e96fa6df697f8"
pins={x["path"]:x for x in m["entries"]}
needed=json.loads(a.closure.read_bytes());assert len(needed)==len(set(needed))==23
assert all(re.fullmatch(r"patsy/[A-Za-z0-9_/]+\.py",x) for x in needed)
with ZipFile(io.BytesIO(wh)) as src:
    row={n:(h,b) for n,h,b in csv.reader(io.StringIO(src.read("patsy-1.0.3.dist-info/RECORD").decode()))}
    pairs=[(n,n) for n in needed];pairs.append(("LICENSE.txt","patsy-1.0.3.dist-info/licenses/LICENSE.txt"))
    with ZipFile(a.out,"x",compression=ZIP_DEFLATED,compresslevel=9) as dst:
        for n,up in sorted(pairs):
            b=src.read(up); pin=pins[n]
            assert pin["size"]==len(b) and pin["sha"]==hashlib.sha1(b"blob %d\0"%len(b)+b).hexdigest(),n
            h="sha256="+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip("=")
            assert row[up]==(h,str(len(b)))
            i=ZipInfo(n,(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o100444<<16
            dst.writestr(i,b,compress_type=ZIP_DEFLATED,compresslevel=9)
with ZipFile(a.out) as z:
    assert len(z.infolist())==24 and len(set(z.namelist()))==24 and a.out.stat().st_size<262144
    assert sum(i.file_size for i in z.infolist())<=2097152
    assert all(i.orig_filename.endswith((".py",".txt")) and i.file_size<=1048576 and stat.S_ISREG(i.external_attr>>16) and not i.flag_bits&1 for i in z.infolist())
print(a.out.stat().st_size,hashlib.sha256(a.out.read_bytes()).hexdigest())
