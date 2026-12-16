"""Prepare host-only isolated provenance checks from existing acquired wheels."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
wheel_dir,archive=(Path(n) for n in sys.argv[1:])
members={"pint":"pint","uncertainties":"uncertainties","flexcache":"flexcache","flexparser":"flexparser",
         "platformdirs":"platformdirs","typing_extensions":"typing_extensions"}
manifest=json.loads((wheel_dir/"manifest.json").read_text())
expected={"pint/facets/plain/registry.py","pint/delegates/txt_defparser/defparser.py","platformdirs/unix.py"}
root=Path("stock"); root.mkdir(); out=zipfile.ZipFile("archived-package-exact.zip","x")
sh=lambda data:hashlib.sha256(data).hexdigest()
with zipfile.ZipFile(archive) as z:
    source={};delta={}
    for item in manifest:
        name=item["name"].replace("-","_")
        if name not in members:continue
        path=wheel_dir/item["filename"]
        assert sh(path.read_bytes())==item["sha256"]
        with zipfile.ZipFile(path) as w:
            record=next(n for n in w.namelist() if n.endswith(".dist-info/RECORD"))
            prefix=record.rsplit("/",1)[0]+"/"
            stock=dict((p,h) for p,h,_ in csv.reader(io.StringIO(w.read(record).decode())))
            folder=members[name]
            paths=[p for p in w.namelist() if p.startswith(folder+"/") or p==folder+".py" or p.startswith(prefix)]
            for p in paths:
                q=Path(p)
                assert not q.is_absolute() and ".." not in q.parts
                if p.endswith("/"):continue
                b=w.read(p)
                (root/q).parent.mkdir(parents=True,exist_ok=True)
                (root/q).write_bytes(b)
                if p not in z.namelist() or p==record:continue
                if p in stock and stock[p]:
                    assert stock[p]=="sha256="+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip("=")
                a=z.read(p)
                if a!=b:
                    # typing_extensions resource in this exact archive was 4.15.0; other version mismatches are failures.
                    assert p in expected,p
                    delta[p]={"stock_sha256":sh(b),"archive_sha256":sh(a)}
                out.writestr(p,a)
                source[p]=sh(a)
    assert set(delta)==expected and "pint/default_en.txt" in source and "pint/constants_en.txt" in source
out.close()
print(json.dumps(dict(archive_sha256=sh(archive.read_bytes()),matched_count=len(source)-len(delta),
                      preexisting_differences=delta,existing_src=source),sort_keys=True,indent=2))
