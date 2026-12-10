import base64, hashlib, importlib.metadata as m, json, pathlib, sys, zipfile
base, out, *pkgs=sys.argv[1:]
manifest={}
with zipfile.ZipFile(base) as old, zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED) as new:
    for name in old.namelist():
        new.writestr(name,old.read(name))
    for pkg in pkgs:
        d=m.distribution(pkg); count=0
        for f in sorted(d.files or [], key=str):
            if f.parts[0]!=pkg and not ('LICENSE' in str(f).upper() or f.name=='METADATA'):
                continue
            if '__pycache__' in f.parts or 'tests' in f.parts or 'benchmarks' in f.parts or (f.parts[0]==pkg and f.suffix not in ('.py','.txt','.json','.lark','.g4')):
                continue
            if any(x in {'.','..'} for x in f.parts) or not f.hash or f.hash.mode!='sha256': raise ValueError(str(f))
            data=d.locate_file(f).read_bytes()
            assert base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip('=')==f.hash.value, str(f)
            new.writestr(f.as_posix(),data)
            count+=1
        assert count>1
        manifest[pkg]={'version':d.version,'files':count}
    new.writestr('l1-research-packages.json',json.dumps(manifest,sort_keys=True))
print(json.dumps(manifest))
