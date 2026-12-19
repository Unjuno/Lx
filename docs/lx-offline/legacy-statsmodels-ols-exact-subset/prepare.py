"""Build the fixed, read-only old OLS directory and LX project locally."""
from hashlib import sha256
from io import BytesIO
import argparse,json
from pathlib import Path
from struct import pack
from zipfile import ZipFile,ZipInfo,ZIP_STORED

ROOT=Path(__file__).resolve().parent
def h(b):return sha256(b).hexdigest()
def pin(f,n,d):
    with Path(f).open('rb') as s:b=s.read(n+1)
    if len(b)!=n or h(b)!=d:raise ValueError("wheel pin mismatch")
    return b
def make(sm,patsy):
    overlay=json.loads((ROOT/'overlay-manifest.json').read_bytes())
    files={}
    wheel=pin(sm,10424154,"c3dd760a6fa80cd5e0371685c697bb9c2c0e6e1f394d975e596a1e6d0bbb9372")
    with ZipFile(BytesIO(wheel)) as z:
        for n,pin_ in overlay['files'].items():
            x=z.read(n)
            if len(x)!=pin_['bytes'] or h(x)!=pin_['sha256']:raise ValueError("wrong wheel source")
            files[n]=x
        for q in overlay['licenses']:
            candidates=[z.read(n) for n in z.namelist() if n.startswith("statsmodels-0.14.5.dist-info/") and n.rsplit('/',1)[-1].startswith("LICENSE")]
            (lic,)=[x for x in candidates if len(x)==q['bytes'] and h(x)==q['sha256']]
            files["statsmodels/"+q['name']]=lic
    wheel=pin(patsy,233318,"d3dbebe8fd5f46e29912d030b63c6268647b59bf788a99e2af28a30234cf357c")
    with ZipFile(BytesIO(wheel)) as z:
        for n in z.namelist():
            if n.startswith("patsy/") and n.endswith(".py") and not n.rsplit("/",1)[-1].startswith("test_"):
                files[n]=z.read(n)
        files["patsy/SOURCE-LICENSE.txt"]=z.read("patsy-1.0.3.dist-info/licenses/LICENSE.txt")
    names=sorted(files)
    head=json.dumps({"schema":"lx.directory/v1","files":[{"path":n,"bytes":len(files[n])} for n in names]},
                    ensure_ascii=True,sort_keys=True,separators=(",",":")).encode("ascii")
    dep=b"LXDIR001"+pack(">I",len(head))+head+b"".join(files[n] for n in names)
    zipbuf=BytesIO()
    with ZipFile(zipbuf,"w",compression=ZIP_STORED) as z:
        for n,b in (("lx_legacy_statsmodels_ols.py",(ROOT/'project_entry.py').read_bytes()),
                    ("fixture.json",(ROOT/'fixture.json').read_bytes())):
            i=ZipInfo(n);i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,b)
    project=zipbuf.getvalue()
    if (len(project),h(project),len(dep),h(dep),len(names))!=(3648,"dd8752eccb374cae918cd74b04def3ad9362d61a0371071b79060dcf22b18ca4",
           971657,"bc1441c61b436718e8845e3028ad5259c63168d9dd3942ba6b36ff6fb736430b",70):
        raise ValueError("immutable local artifacts changed")
    return project,dep
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("statsmodels_wheel");a.add_argument("patsy_wheel");a.add_argument("--write",type=Path);q=a.parse_args()
    p,d=make(q.statsmodels_wheel,q.patsy_wheel)
    if q.write:
        q.write.mkdir(mode=0o700)
        (q.write/"project.zip").write_bytes(p);(q.write/"directory.lxd").write_bytes(d)
    print(json.dumps({"project_id":h(p),"directory_dependency_id":h(d),"project_bytes":len(p),"directory_bytes":len(d),
                      "guest_starts":0,"network":False,"scope":"prepared locally only"},sort_keys=True))
