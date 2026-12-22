"""Private old Dask byte preparation; reads only exact supplied wheels."""
import argparse,base64,hashlib,io,json,os,pathlib,zipfile
P=pathlib.Path
PACKER="\"\"\"Repack the pinned public Dask wheel for the fixed synchronous array case.\"\"\"\nimport hashlib\nimport io\nimport json\nfrom pathlib import Path, PurePosixPath\nimport re\nimport stat\nimport struct\nfrom zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED\n\nroot = Path(__file__).resolve().parent\nsha = lambda b: hashlib.sha256(b).hexdigest()\nlock = json.loads((root / \"public-wheel-pins.json\").read_text())\npackages = {}\nmetadata = {}\nsuffix = (\".py\", \".txt\", \".json\", \".csv\", \".npy\", \".npz\", \".rst\", \".md\", \".toml\", \".yaml\", \".yml\",\n          \".ini\", \".cfg\", \".xml\", \".html\", \".css\", \".svg\", \".png\", \".jpg\", \".jpeg\", \".pyi\", \".typed\", \".dat\", \".tsv\")\nfor spec in lock:\n    w = root / spec[\"filename\"]\n    body = w.read_bytes()\n    assert len(body)==spec[\"bytes\"] and sha(body)==spec[\"sha256\"], w.name\n    dist = spec[\"name\"].lower()\n    src = \"yaml\" if dist==\"pyyaml\" else dist\n    roots={src,\"tlz\"} if dist==\"toolz\" else {src}\n    files={}\n    with ZipFile(io.BytesIO(body)) as archive:\n        for entry in archive.infolist():\n            p = entry.filename\n            pp = PurePosixPath(p)\n            if entry.is_dir() or (pp.parts[0] not in roots and not (len(pp.parts)==2 and pp.parts[0].endswith(\".dist-info\")\n                    and pp.parts[1] in (\"WHEEL\", \"METADATA\"))):\n                continue\n            assert not pp.is_absolute() and len(p)<=240 and not set(pp.parts)&{\"..\",\".\"}\n            assert stat.S_IFMT(entry.external_attr>>16) in (0,stat.S_IFREG) and not entry.flag_bits&1\n            if not p.endswith(suffix) and not re.fullmatch(r\"[A-Za-z0-9_.-]+[.]dist-info/(?:METADATA|WHEEL)\",p):\n                continue\n            if dist==\"dask\" and (set(pp.parts[1:])&{\"tests\",\"dataframe\",\"bag\",\"_array_expr\"}):\n                continue\n            files[p]=archive.read(entry)\n        # Never keep a native wheel extension or load a shared library.\n    assert files\n    metadata[dist]={\"version\":spec[\"version\"],\"files\":len(files),\"expanded_bytes\":sum(map(len,files.values()))}\n    packages[dist]=files\n\ndef collect(names):\n    all_files={}\n    for n in names:\n        for p,b in packages[n].items():\n            assert p not in all_files\n            all_files[p]=b\n    return dict(sorted(all_files.items()))\ndef archive(files, method=ZIP_DEFLATED):\n    out=io.BytesIO()\n    with ZipFile(out,\"w\") as z:\n        for p,b in files.items():\n            i=ZipInfo(p); i.create_system=3; i.external_attr=0o100644<<16\n            z.writestr(i,b,compress_type=method,compresslevel=9 if method==ZIP_DEFLATED else None)\n    return out.getvalue()\n\ntarget = root / \"prepared-r2\"\ntarget.mkdir()\nselected={\"directory_dependency\":collect((\"dask\",\"toolz\",\"pyyaml\")),\n          \"small_dependency_a\":collect((\"fsspec\",\"partd\",\"locket\",\"cloudpickle\")),\n          \"small_dependency_b\":collect((\"click\",\"packaging\"))}\nd = selected[\"directory_dependency\"]\nm = json.dumps({\"schema\":\"lx.directory/v1\",\"files\":[{\"path\":n,\"bytes\":len(b)} for n,b in d.items()]},separators=(\",\",\":\")).encode()\npacked={\"directory_dependency\":b\"LXDIR001\"+struct.pack(\">I\",len(m))+m+b\"\".join(d.values()),\n        \"small_dependency_a\":archive(selected[\"small_dependency_a\"]),\n        \"small_dependency_b\":archive(selected[\"small_dependency_b\"]),\n        \"project\":archive({\"lx_original_dask_sync.py\":(root/\"lx_original_dask_sync.py\").read_bytes()},ZIP_STORED)}\nbounds={\"directory_dependency\":(2*1024**2,256),\"small_dependency_a\":(256*1024,128),\"small_dependency_b\":(256*1024,128)}\nfor k,(byte_limit,file_limit) in bounds.items():\n    if len(packed[k])>byte_limit or len(selected[k])>file_limit:\n        raise ValueError((k,len(packed[k]),len(selected[k]),byte_limit,file_limit))\n    if k.startswith(\"small\"):\n        assert sum(map(len,selected[k].values()))<=2*1024**2\n    assert max(map(len,selected[k].values()))<=1024**2\nfor k,b in packed.items():\n    (target/(k+\".bin\")).write_bytes(b)\nfor path,b in d.items():\n    p=target/\"host_directory\"/path\n    p.parent.mkdir(parents=True,exist_ok=True)\n    p.write_bytes(b)\nmanifest={\"scope\":\"fixed original Dask synchronous array workload; no WASI or Site claim\", \"format\":\"one directory and two pure-source ZIPs\",\n          \"omitted_not_claimed\":\"Dask test/bag/dataframe/experimental array-expression subtrees and PyYAML platform binary\",\n          \"packages\":metadata,\"artifacts\":{k:{\"sha256\":sha(b),\"bytes\":len(b),\"paths\":len(selected.get(k,{\"lx_original_dask_sync.py\":None}))}\n                                            for k,b in packed.items()}}\n(target/\"manifest.json\").write_text(json.dumps(manifest,indent=2,sort_keys=True)+\"\\n\")\nprint(json.dumps(manifest,sort_keys=True))\n"
LOCK="[\n  {\n    \"name\": \"click\",\n    \"version\": \"8.5.1\",\n    \"filename\": \"click-8.5.1-py3-none-any.whl\",\n    \"url\": \"https://files.pythonhosted.org/packages/31/7d/164b7ffc8624fe9efb4221bf9af485d5c1e41b9ae118045d2b6dc5457d8b/click-8.5.1-py3-none-any.whl\",\n    \"bytes\": 126163,\n    \"sha256\": \"8bb5376d2006950386f8c6427613334a2acadc5f559cb80e638d00b4df957e37\"\n  },\n  {\n    \"name\": \"cloudpickle\",\n    \"version\": \"3.1.3\",\n    \"filename\": \"cloudpickle-3.1.3-py3-none-any.whl\",\n    \"url\": \"https://files.pythonhosted.org/packages/a4/42/3b121b42b114919ffc6195a81c1c7065a465f62f46477fbdb87a07699e51/cloudpickle-3.1.3-py3-none-any.whl\",\n    \"bytes\": 22399,\n    \"sha256\": \"1654f4f18e416447210a63c5c25a135d65a292156aa5fa519dfa4baf7726dddb\"\n  },\n  {\n    \"name\": \"dask\",\n    \"version\": \"2025.5.1\",\n    \"filename\": \"dask-2025.5.1-py3-none-any.whl\",\n    \"url\": \"https://files.pythonhosted.org/packages/38/30/53b0844a7a4c6b041b111b24ca15cc9b8661a86fe1f6aaeb2d0d7f0fb1f2/dask-2025.5.1-py3-none-any.whl\",\n    \"bytes\": 1474226,\n    \"sha256\": \"3b85fdaa5f6f989dde49da6008415b1ae996985ebdfb1e40de2c997d9010371d\"\n  },\n  {\n    \"name\": \"fsspec\",\n    \"version\": \"2026.9.0\",\n    \"filename\": \"fsspec-2026.9.0-py3-none-any.whl\",\n    \"url\": \"https://files.pythonhosted.org/packages/6c/c0/a98505f18594f1bce828bb159cec0fcf9860562f1a2c85913409fc8f3d9e/fsspec-2026.9.0-py3-none-any.whl\",\n    \"bytes\": 221738,\n    \"sha256\": \"8dd6e646e99ea382bd85f97a45e6b526a442d79423a7dc673f1e2756d05fcb5f\"\n  },\n  {\n    \"name\": \"locket\",\n    \"version\": \"1.0.0\",\n    \"filename\": \"locket-1.0.0-py2.py3-none-any.whl\",\n    \"url\": \"https://files.pythonhosted.org/packages/db/bc/83e112abc66cd466c6b83f99118035867cecd41802f8d044638aa78a106e/locket-1.0.0-py2.py3-none-any.whl\",\n    \"bytes\": 4398,\n    \"sha256\": \"b6c819a722f7b6bd955b80781788e4a66a55628b858d347536b7e81325a3a5e3\"\n  },\n  {\n    \"name\": \"packaging\",\n    \"version\": \"26.4\",\n    \"filename\": \"packaging-26.4-py3-none-any.whl\",\n    \"url\": \"https://files.pythonhosted.org/packages/ba/7b/5504f91c9c2733f693d7759e50ede5d27119d4da7e5836c46d3b5ff81d56/packaging-26.4-py3-none-any.whl\",\n    \"bytes\": 140049,\n    \"sha256\": \"81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2\"\n  },\n  {\n    \"name\": \"partd\",\n    \"version\": \"1.4.2\",\n    \"filename\": \"partd-1.4.2-py3-none-any.whl\",\n    \"url\": \"https://files.pythonhosted.org/packages/71/e7/40fb618334dcdf7c5a316c0e7343c5cd82d3d866edc100d98e29bc945ecd/partd-1.4.2-py3-none-any.whl\",\n    \"bytes\": 18905,\n    \"sha256\": \"978e4ac767ec4ba5b86c6eaa52e5a2a3bc748a2ca839e8cc798f1cc6ce6efb0f\"\n  },\n  {\n    \"name\": \"PyYAML\",\n    \"version\": \"6.0.4\",\n    \"filename\": \"pyyaml-6.0.4-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl\",\n    \"url\": \"https://files.pythonhosted.org/packages/94/80/1d27f7084b983b7cfd1fb35e65a38276d9eddfdcdabc0922bb26cf9521bc/pyyaml-6.0.4-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl\",\n    \"bytes\": 849249,\n    \"sha256\": \"93bfb2459195406a518e2f487a9bbf01df240175f31e06f5a252ac6734c7bbf0\"\n  },\n  {\n    \"name\": \"toolz\",\n    \"version\": \"1.2.0\",\n    \"filename\": \"toolz-1.2.0-py3-none-any.whl\",\n    \"url\": \"https://files.pythonhosted.org/packages/db/17/4c8beb6c8c4176c6bf143bfd7e1e4dd6719b00ced90738c7ac471b71c1df/toolz-1.2.0-py3-none-any.whl\",\n    \"bytes\": 60789,\n    \"sha256\": \"890f820b1cb8152785aaf9386d8707770110809035800985ca65cb24ce1120ef\"\n  }\n]\n"
ORIGINAL="\"\"\"Original Linux scientific fixture: synchronous Dask integer sum.\"\"\"\nimport json\nimport os\nimport sys\nif sys.platform==\"wasi\":\n    os.environ[\"DASK_CONFIG\"]=\"/work/.no-dask-user-config\"\nimport dask\nimport dask.array as da\nimport numpy as np\nassert dask.__version__==\"2025.5.1\", \"incorrect original Dask version\"\na=da.arange(100000,chunks=8192,dtype=np.int64)\nv=int(a.sum().compute(scheduler=\"synchronous\"))\nassert v==4999950000\nprint(json.dumps({\"case\":\"dask\",\"dask\":dask.__version__,\"numpy\":np.__version__,\"platform\":sys.platform,\n                  \"records\":int(a.size),\"chunks\":a.npartitions,\"sum\":v},sort_keys=True))\n"
GUEST="\"\"\"Original Linux scientific fixture: synchronous Dask integer sum.\"\"\"\nimport json\nimport os\nimport sys\nif sys.platform==\"wasi\":\n    os.environ[\"DASK_CONFIG\"]=\"/work/.no-dask-user-config\"\nimport dask\nimport dask.array as da\nimport numpy as np\nassert dask.__version__==\"2025.5.1\", \"incorrect original Dask version\"\na=da.arange(100000,chunks=8192,dtype=np.int64)\nv=int(a.sum().compute(scheduler=\"synchronous\"))\nassert v==4999950000\nraw=(json.dumps({\"case\":\"dask\",\"dask\":dask.__version__,\"numpy\":np.__version__,\"platform\":sys.platform,\n                  \"records\":int(a.size),\"chunks\":a.npartitions,\"sum\":v},sort_keys=True)+\"\\n\").encode(\"utf-8\")\nfd=json.loads(os.environ[\"L1_OUTPUT_FDS\"])[\"dask-metrics\"]\nif os.write(fd,raw)!=len(raw):\n    raise OSError(\"dask-metrics short write\")\n"
OLD_TAIL="print(json.dumps({\"case\":\"dask\",\"dask\":dask.__version__,\"numpy\":np.__version__,\"platform\":sys.platform,\n                  \"records\":int(a.size),\"chunks\":a.npartitions,\"sum\":v},sort_keys=True))\n"
NEW_TAIL="raw=(json.dumps({\"case\":\"dask\",\"dask\":dask.__version__,\"numpy\":np.__version__,\"platform\":sys.platform,\n                  \"records\":int(a.size),\"chunks\":a.npartitions,\"sum\":v},sort_keys=True)+\"\\n\").encode(\"utf-8\")\nfd=json.loads(os.environ[\"L1_OUTPUT_FDS\"])[\"dask-metrics\"]\nif os.write(fd,raw)!=len(raw):\n    raise OSError(\"dask-metrics short write\")\n"
ENTRY="lx_original_dask_sync"
OLD=(769,"71d785bbcb83d698a56b9b8e7fb2853d704af8e25df454c57b54a37950688d55")
NEEDED={
 "directory_dependency":("dask-directory.lxd",1953254,"65caef52738e6bae38406b6b68e7629d84ba5cb97ffbe8f6d9ed82fa1c42e1a0"),
 "small_dependency_a":("dask-dependency-a.zip",256838,"a642b4cc79b7265014555c963ad11a404378dac32a274db0e1c134c18fff71d0"),
 "small_dependency_b":("dask-dependency-b.zip",256168,"bb419ca856b196202df94e4f6a8f6596150aaf5b012eeec4a8f710de18e60b73")}
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(b):return (len(b),sha(b))
def gitblob(b):return hashlib.sha1(b"blob %d\0"%len(b)+b).hexdigest()
def need(ok,label):
    if not ok:raise ValueError(label)
class ReadMap:
    def __init__(self,items,k=None):
        self.items=items
        self.k=k
    def __truediv__(self,n):
        need(isinstance(n,str) and n in self.items and self.k is None,"unexpected packer input")
        return ReadMap(self.items,n)
    @property
    def name(self):return self.k
    def read_bytes(self):return self.items[self.k]
    def read_text(self):return self.read_bytes().decode("utf-8")
def project(src):
    out=io.BytesIO()
    e=zipfile.ZipInfo(ENTRY+".py")
    e.create_system=3
    e.external_attr=0o100644<<16
    with zipfile.ZipFile(out,"w") as z:z.writestr(e,src.encode(),compress_type=zipfile.ZIP_STORED)
    return out.getvalue()
def source_check():
    need(gitblob(PACKER.encode())=="a37a40c8bf15ba03256c12d4d3be0424a947da82","old packer identity")
    need(sha(LOCK.encode())=="184f895cdd0b08aea7b03535076b7e3d2af0d5bbf4eb00a0a507f10ebfc61b4e","old wheel lock identity")
    need(gitblob(ORIGINAL.encode())=="fc24b33ef542f3b300a481f78d1c595f3035da4c","old guest source identity")
    need(ORIGINAL.endswith(OLD_TAIL) and GUEST==ORIGINAL[:-len(OLD_TAIL)]+NEW_TAIL,"non-sink change")
    need(pin(project(ORIGINAL))==OLD,"old project exact bytes mismatch")
    compile(GUEST,ENTRY+".py","exec",dont_inherit=True)
    return project(GUEST)
def read_exact(p,s,h):
    need(p.is_file() and p==p.resolve() and p.stat().st_size==s,"missing exact wheel: "+p.name)
    with p.open("rb") as f: b=f.read(s+1)
    need(pin(b)==(s,h),"wrong wheel: "+p.name)
    return b
def assemble(wheel_dir,held_packaging):
    project_raw=source_check()
    lock=json.loads(LOCK)
    need(len(lock)==9 and sum(x["bytes"] for x in lock)==2917916,"old nine wheel closure")
    objects={"public-wheel-pins.json":LOCK.encode(),"lx_original_dask_sync.py":ORIGINAL.encode()}
    for x in lock:
        here=held_packaging if x["name"]=="packaging" else wheel_dir/x["filename"]
        need(here.name==x["filename"],"wrong locked basename")
        objects[x["filename"]]=read_exact(here,x["bytes"],x["sha256"])
    start='root = Path(__file__).resolve().parent\n'
    target='target = root / "prepared-r2"\ntarget.mkdir()\n'
    stop='for k,b in packed.items():\n'
    need(PACKER.count(start)==PACKER.count(target)==PACKER.count(stop)==1,"unexpected old IO split")
    pure=PACKER.split(stop)[0].replace(start,"root = read_only_mapped_held_bytes\n").replace(target,"")
    space={"__name__":"pinned_dask_old_preparation","read_only_mapped_held_bytes":ReadMap(objects)}
    exec(compile(pure,"<exact old Dask pack code until write boundary>","exec"),space)
    old=space["packed"]
    need(pin(old["project"])==OLD and source_check()==project_raw,"old project not identical")
    files={"project.zip":project_raw}
    for k,(name,n,h) in NEEDED.items():
        raw=old[k]
        need(pin(raw)==(n,h),"changed old dependency "+name)
        files[name]=raw
    return files
def main():
    a=argparse.ArgumentParser()
    a.add_argument("new_eight_wheel_dir",type=P)
    a.add_argument("already_held_packaging",type=P)
    a.add_argument("--stage",type=P)
    o=a.parse_args()
    need(o.new_eight_wheel_dir.is_absolute() and o.new_eight_wheel_dir.resolve()==o.new_eight_wheel_dir
         and o.new_eight_wheel_dir.is_dir(),"explicit canonical permitted wheel directory")
    files=assemble(o.new_eight_wheel_dir,o.already_held_packaging)
    report={"schema":"lx.local.old_dask_named_candidate/v1","entry_module":ENTRY,
        "output":{"name":"dask-metrics","max_bytes":1024},"no_external_input":True,
        "files":{k:list(pin(b)) for k,b in files.items()},"guests_started":0,"network_calls":0}
    if o.stage:
        dest=o.stage
        need(dest.is_absolute() and dest.resolve()==dest and not os.path.lexists(dest),"new canonical private stage")
        os.umask(0o077)
        dest.mkdir(mode=0o700)
        for n,b in {**files,"candidate.json":json.dumps(report,sort_keys=True,separators=(",",":")).encode()+b"\n"}.items():
            with (dest/n).open("xb") as f:
                f.write(b)
                f.flush()
                os.fsync(f.fileno())
    print(json.dumps(report,sort_keys=True,separators=(",",":")))
if __name__=="__main__":main()
