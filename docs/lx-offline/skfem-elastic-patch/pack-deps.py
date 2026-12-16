"""Prepare the source-pinned, operation-scoped scikit-fem project dependency."""
import argparse,base64,csv,hashlib,io,json,re,stat
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo
p=argparse.ArgumentParser()
p.add_argument("wheel",type=Path);p.add_argument("manifest",type=Path);p.add_argument("closure",type=Path);p.add_argument("out",type=Path)
a=p.parse_args()
w=a.wheel.read_bytes()
assert len(w)==165109 and hashlib.sha256(w).hexdigest()=="cc9f2f2ab0f608f228a72f1eb53e0efb93c900991aad0ca355d9355b5034fe5f"
m=json.loads(a.manifest.read_bytes())
assert m["commit"]=="f598e787feadcc63f077e41bf95d93a784f6c172"
entries={x["path"]:x for x in m["entries"]}
allowed=json.loads(a.closure.read_bytes())
assert len(allowed)==len(set(allowed))==118
assert all(re.fullmatch(r"skfem/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.py",x) for x in allowed)
with ZipFile(io.BytesIO(w)) as wheel:
    RECORD="scikit_fem-11.0.0.dist-info/RECORD"
    record={name:(digest,size) for name,digest,size in csv.reader(io.StringIO(wheel.read(RECORD).decode()))}
    paths=[(name,name,name) for name in sorted(allowed)]
    paths.insert(0,("LICENSE.txt","scikit_fem-11.0.0.dist-info/licenses/LICENSE","LICENSE"))
    with ZipFile(a.out,"x",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for dest,name,source in paths:
            data=wheel.read(name)
            p=entries[source]
            assert p["size"]==len(data) and p["sha"]==hashlib.sha1(b"blob %d\0"%len(data)+data).hexdigest(),source
            digest="sha256="+base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
            assert record[name]==(digest,str(len(data))),name
            i=ZipInfo(dest,(1980,1,1,0,0,0)); i.create_system=3;i.external_attr=0o100444<<16
            z.writestr(i,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(a.out) as z:
        assert len(z.infolist())==119 and len(set(z.namelist()))==119 and a.out.stat().st_size<262144
        assert sum(i.file_size for i in z.infolist())<=2097152
        for i in z.infolist():
            assert i.filename.endswith((".py",".txt")) and i.file_size<=1048576
            assert i.compress_type==ZIP_DEFLATED and stat.S_ISREG(i.external_attr>>16) and not (i.flag_bits&1)
print(a.out.stat().st_size,hashlib.sha256(a.out.read_bytes()).hexdigest())
