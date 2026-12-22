"""Use only the five already approved exact Optuna wheels. No network or guest."""
import argparse,base64,hashlib,json,os,pathlib
P=pathlib.Path
PREPARE="\"\"\"Prepare the official dependency objects in memory; no network or filesystem writes.\"\"\"\nimport base64\nimport hashlib\nfrom io import BytesIO\nimport json\nfrom pathlib import Path\nimport re\nfrom zipfile import ZipFile,ZipInfo,ZIP_DEFLATED\n\nBASE=Path(__file__).resolve().parent\nALLOWED=re.compile(r\"(?:\\.(?:py|txt|json|csv|npy|npz|safetensors|lark|rst|md|toml|yaml|yml|ini|cfg|xml|html|css|svg|png|jpg|jpeg|pyi|typed)$|^[A-Za-z0-9_.-]+[.]dist-info/(?:METADATA|WHEEL)$)\")\nLOADER=\"lx_legacy_optuna_grid\"\nOMITTED=[]\n\ndef sha(x): return hashlib.sha256(x).hexdigest()\n\ndef files(r):\n    name=r[\"filename\"]\n    if \"/\" in name or \"\\\\\" in name: raise ValueError(name)\n    raw=(BASE/\"wheel-cache\"/name).read_bytes()\n    if len(raw)!=r[\"size\"] or sha(raw)!=r[\"sha256\"]: raise ValueError(\"wheel identity\")\n    out={}\n    with ZipFile(BytesIO(raw)) as z:\n        for i in z.infolist():\n            p=i.filename\n            if i.is_dir(): continue\n            parts=p.split(\"/\")\n            if len(p)>240 or len(parts)>12 or any(x in (\"\",\".\",\"..\") or not re.fullmatch(r\"[A-Za-z0-9_.-]+\",x) for x in parts):\n                raise ValueError(\"unexpected wheel path\")\n            if \".dist-info/licenses/\" in p and not ALLOWED.search(p):\n                p+=\".txt\" # Retain the original license bytes under an allowed name.\n            if not ALLOWED.search(p):\n                OMITTED.append([r[\"name\"],i.filename])\n                continue\n            if p in out or i.file_size>1048576: raise ValueError(\"unexpected wheel entry\")\n            out[p]=z.read(i)\n    return out\n\ndef digest(label,b):\n    return {\"label\":label,\"bytes\":len(b),\"sha256\":sha(b),\"base64\":base64.b64encode(b).decode()}\n\ndef combine(*groups):\n    d={}\n    for g in groups:\n        if set(g)&set(d): raise ValueError(\"dependency path collision\")\n        d.update(g)\n    return d\n\ndef zip_pack(d):\n    if not 1<=len(d)<=128 or sum(map(len,d.values()))>2**21: raise ValueError(\"ZIP bounds\")\n    out=BytesIO()\n    with ZipFile(out,\"w\",compression=ZIP_DEFLATED,compresslevel=9) as z:\n        for path,buf in sorted(d.items()):\n            i=ZipInfo(path)\n            i.create_system=3;i.external_attr=0o100644<<16\n            z.writestr(i,buf,compress_type=ZIP_DEFLATED,compresslevel=9)\n    if out.tell()>2**18: raise ValueError(\"ZIP transport bound\")\n    return out.getvalue()\n\ndef directory(d):\n    if not 1<=len(d)<=256: raise ValueError(\"directory count\")\n    raw=json.dumps({\"schema\":\"lx.directory/v1\",\"files\":[{\"path\":k,\"bytes\":len(data)} for k,data in sorted(d.items())]},\n                   separators=(\",\",\":\"),ensure_ascii=True).encode()\n    if len(raw)>65536: raise ValueError(\"directory metadata\")\n    packed=b\"LXDIR001\"+len(raw).to_bytes(4,\"big\")+raw+b\"\".join(data for _,data in sorted(d.items()))\n    if not 13<=len(packed)<=2**21: raise ValueError(\"directory size\")\n    return packed\n\ndef prepare():\n    d={r[\"name\"]:files(r) for r in json.loads((BASE/\"upstream-lock.json\").read_bytes())}\n    path=\"optuna/storages/_rdb/storage.py\"\n    original=d[\"optuna\"][path]\n    if sha(original)!=\"64d32c148e81ca1872589f237491c42c8713b496ae98bc7c8ad9845e37032b27\": raise ValueError(\"unexpected RDB source\")\n    before=b\"import sqlite3\\n\"\n    marker=b\"_logger = optuna.logging.get_logger(__name__)\\n\"\n    if original.count(before)!=1 or original.count(marker)!=1: raise ValueError(\"unexpected RDB import location\")\n    scoped=original.replace(before,b\"\",1).replace(marker,b\"sqlite3 = _LazyImport(\\\"sqlite3\\\")\\n\\n\"+marker,1)\n    d[\"optuna\"][path]=scoped\n    edits=[{\"path\":path,\"original\":sha(original),\"scoped\":sha(scoped),\n            \"change\":\"defer unused native SQLite import; leave GridSampler, Study and InMemoryStorage unchanged\"}]\n    deps=[digest(\"colorlog+tqdm\",zip_pack(combine(d[\"colorlog\"],d[\"tqdm\"]))),\n          digest(\"packaging+typing-extensions\",zip_pack(combine(d[\"packaging\"],d[\"typing-extensions\"])))]\n    project=digest(\"project\",zip_pack({LOADER+\".py\":(BASE/'lx_legacy_optuna_grid_scoped.py').read_bytes()}))\n    return {\"compatibility_edits\":edits,\"entry_module\":LOADER,\"project\":project,\"directory\":digest(\"optuna\",directory(d[\"optuna\"])),\n            \"dependency_zips\":deps,\"omitted_out_of_scope\":OMITTED,\"optuna_directory_files\":len(d[\"optuna\"])}\nif __name__==\"__main__\":\n    print(json.dumps(prepare(),sort_keys=True))\n"
LOCK="[\n  {\n    \"name\": \"optuna\",\n    \"version\": \"4.3.0\",\n    \"filename\": \"optuna-4.3.0-py3-none-any.whl\",\n    \"size\": 386567,\n    \"url\": \"https://files.pythonhosted.org/packages/d9/dd/0b593d1a5ee431b33a1fdf4ddb5911c312ed3bb598ef9e17457af2ee7b34/optuna-4.3.0-py3-none-any.whl\",\n    \"sha256\": \"0ea1a01c99c09cbdf3e2dcd9af01dea86778d9fa20ca26f0238a98e7462d8dcb\"\n  },\n  {\n    \"name\": \"colorlog\",\n    \"version\": \"6.12.0\",\n    \"filename\": \"colorlog-6.12.0-py3-none-any.whl\",\n    \"size\": 12239,\n    \"url\": \"https://files.pythonhosted.org/packages/d4/19/0b6647bf5e331521e55d2b63bfbdc210bd9cd605189273f03614a05f702d/colorlog-6.12.0-py3-none-any.whl\",\n    \"sha256\": \"30d392604e9110045a2c2aeefc27d7a017abbab63f3a8aee594eac0801df784e\"\n  },\n  {\n    \"name\": \"tqdm\",\n    \"version\": \"4.70.1\",\n    \"filename\": \"tqdm-4.70.1-py3-none-any.whl\",\n    \"size\": 80199,\n    \"url\": \"https://files.pythonhosted.org/packages/a7/03/921a3d3c75785aca9ebfbfcabfbc3a1be12e2ab5265deb026d55a5a3f83e/tqdm-4.70.1-py3-none-any.whl\",\n    \"sha256\": \"c293e525e6fef9c20e8728fd4612df02a0aa31bb5fe91ecd93e123b1b7bffa73\"\n  },\n  {\n    \"name\": \"packaging\",\n    \"version\": \"26.4\",\n    \"filename\": \"packaging-26.4-py3-none-any.whl\",\n    \"size\": 140049,\n    \"url\": \"https://files.pythonhosted.org/packages/ba/7b/5504f91c9c2733f693d7759e50ede5d27119d4da7e5836c46d3b5ff81d56/packaging-26.4-py3-none-any.whl\",\n    \"sha256\": \"81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2\"\n  },\n  {\n    \"name\": \"typing-extensions\",\n    \"version\": \"4.16.0\",\n    \"filename\": \"typing_extensions-4.16.0-py3-none-any.whl\",\n    \"size\": 45571,\n    \"url\": \"https://files.pythonhosted.org/packages/49/d3/b8441a820a491ddfc024b0b0cf0393375b75ea13866d9c66727e54c2fc80/typing_extensions-4.16.0-py3-none-any.whl\",\n    \"sha256\": \"481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8\"\n  }\n]\n"
ORIGINAL="import json\ntry:\n    import optuna\nexcept Exception as error:\n    print(json.dumps({\"phase\":\"import\",\"type\":type(error).__name__,\"missing\":getattr(error,\"name\",None),\n                      \"message\":str(error)[:220]},sort_keys=True,separators=(\",\",\":\")))\n    raise SystemExit(1)\n\n# The seed, grid, trial budget, objective and Optuna APIs are those of the old fixed example.\noptuna.logging.set_verbosity(optuna.logging.CRITICAL)\nstudy=optuna.create_study(sampler=optuna.samplers.GridSampler({\"x\":[0,1,2,3]},seed=4))\nstudy.optimize(lambda t:(t.suggest_int(\"x\",0,3)-2)**2,n_trials=4)\nif study.best_value != 0 or study.best_params != {\"x\":2}:\n    raise ValueError(\"legacy Optuna objective mismatch\")\nresult={\"case\":\"optuna\",\"version\":optuna.__version__,\"best_params\":study.best_params,\n        \"best_value\":study.best_value,\"trials\":[{\"x\":q.params[\"x\"],\"v\":q.value,\"state\":q.state.name} for q in study.trials]}\nprint(json.dumps(result,sort_keys=True,separators=(\",\",\":\"),allow_nan=False))\n"
GUEST="import json\ntry:\n    import optuna\nexcept Exception as error:\n    print(json.dumps({\"phase\":\"import\",\"type\":type(error).__name__,\"missing\":getattr(error,\"name\",None),\n                      \"message\":str(error)[:220]},sort_keys=True,separators=(\",\",\":\")))\n    raise SystemExit(1)\n\n# The seed, grid, trial budget, objective and Optuna APIs are those of the old fixed example.\noptuna.logging.set_verbosity(optuna.logging.CRITICAL)\nstudy=optuna.create_study(sampler=optuna.samplers.GridSampler({\"x\":[0,1,2,3]},seed=4))\nstudy.optimize(lambda t:(t.suggest_int(\"x\",0,3)-2)**2,n_trials=4)\nif study.best_value != 0 or study.best_params != {\"x\":2}:\n    raise ValueError(\"legacy Optuna objective mismatch\")\nresult={\"case\":\"optuna\",\"version\":optuna.__version__,\"best_params\":study.best_params,\n        \"best_value\":study.best_value,\"trials\":[{\"x\":q.params[\"x\"],\"v\":q.value,\"state\":q.state.name} for q in study.trials]}\nraw=(json.dumps(result,sort_keys=True,separators=(\",\",\":\"),allow_nan=False)+\"\\n\").encode(\"utf-8\")\nimport os\nfd=json.loads(os.environ[\"L1_OUTPUT_FDS\"])[\"grid-metrics\"]\nif os.write(fd,raw)!=len(raw):\n    raise OSError(\"grid-metrics short write\")\n"
OLD=(685,"ac0287252c7a442b705703523fe3a1915aef315df6453b3fdb444305223a13df")
NEW=(786,"2bdcd8938af768cecd8b897a7ce1dfa2fef0ecfcf2bd97705dbb02979b049fd9")
ENTRY="lx_legacy_optuna_grid"
NEEDED={
 "optuna-directory.lxd":(1345891,"1fe169411aa5531818bca771478939b0869bf4d5ebc19a7cda55cdc4c9f18e35"),
 "optuna-dependency-a.zip":(85885,"83fa7bf6ae60355317f6238b7e01950c556994f973b3e6aa8ca5a7f51e140d64"),
 "optuna-dependency-b.zip":(182420,"c58f882ff52d02e15fa2d578f59a1679c96543c04dbaa18ba1a42d6a8d83812a")}
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(b):return (len(b),sha(b))
def need(ok,e):
    if not ok:raise ValueError(e)
class ReadOnlyMap:
    def __init__(self,objects,parts=()):
        self.objects=objects
        self.parts=parts
    def __truediv__(self,token):
        need(isinstance(token,str) and token not in (".","..","") and "/" not in token,"unapproved input path")
        return ReadOnlyMap(self.objects,self.parts+(token,))
    def read_bytes(self):return self.objects[self.parts]
def read_wheel(p,expected):
    need(p.is_file() and p.resolve()==p and p.stat().st_size==expected[0],"missing exact wheel: "+p.name)
    with p.open("rb") as f: raw=f.read(expected[0]+1)
    need(pin(raw)==expected,"wrong exact wheel: "+p.name)
    return raw
def prepare(cache):
    need(pin(PREPARE.encode())==(4300,"151edc6afb107d801a051136caf34281caa3cfa6c3cc76c333c13ecc41cf7240"),"packer source changed")
    need(pin(LOCK.encode())==(1828,"9856250eb9305f024e04e83b692d2feeebed2f38bc972aa37060c5e851cbba76"),"wheel lock changed")
    need(pin(ORIGINAL.encode())==(985,"d2c6ed20237239bf9ca55a3cd376a6614889bdd3eb60f91522756e3aa33e9f85"),"old representative source changed")
    need(pin(GUEST.encode())==(1151,"247a768cb6bc3ebf8fa8205f9ca83d662d575d60b0871889d90e21320b377b51"),"new sink source changed")
    wheels=json.loads(LOCK)
    need(len(wheels)==5 and sum(w["size"] for w in wheels)==664625,"exact wheel set")
    mem={("upstream-lock.json",):LOCK.encode(),("lx_legacy_optuna_grid_scoped.py",):ORIGINAL.encode()}
    for w in wheels:
        mem[("wheel-cache",w["filename"])]=read_wheel(cache/w["filename"],(w["size"],w["sha256"]))
    scope={"__file__":"/read_only_assembly/prepare_scoped.py","__name__":"pinned_optuna_builder"}
    exec(compile(PREPARE,scope["__file__"],"exec"),scope)
    scope["BASE"]=ReadOnlyMap(mem)
    built=scope["prepare"]()
    need(built["optuna_directory_files"]==222 and built["entry_module"]==ENTRY and len(built["compatibility_edits"])==1,"old closure changed")
    need(built["compatibility_edits"][0]["original"]=="64d32c148e81ca1872589f237491c42c8713b496ae98bc7c8ad9845e37032b27"
      and built["compatibility_edits"][0]["scoped"]=="36eae5b61ba3729095366a670e1336e46269892e99cfa13c0a7fc1f48b9f35b7","old RDB import-only patch changed")
    need(pin(base64.b64decode(built["project"]["base64"],validate=True))==OLD,"original Project bytes changed")
    files={}
    for name,part in zip(NEEDED,[built["directory"],*built["dependency_zips"]],strict=True):
        data=base64.b64decode(part["base64"],validate=True)
        need(pin(data)==NEEDED[name],"old exact sidecar changed: "+name)
        files[name]=data
    project=scope["zip_pack"]({ENTRY+".py":GUEST.encode()})
    need(pin(project)==NEW,"new exact Project differs")
    compile(GUEST,ENTRY+".py","exec",dont_inherit=True)
    return {"project.zip":project,**files}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("preapproved_wheel_dir",type=P)
    ap.add_argument("--stage",type=P)
    a=ap.parse_args()
    root=a.preapproved_wheel_dir
    need(root.is_absolute() and root==root.resolve() and root.is_dir(),"explicit canonical wheel root")
    files=prepare(root)
    report={"schema":"lx.local.legacy_optuna_named_candidate/v1","entry_module":ENTRY,"output":{"name":"grid-metrics","max_bytes":1024},"no_external_input":True,"files":{k:list(pin(v)) for k,v in files.items()},"scope":"fixed material preparation only", "guests_started":0}
    if a.stage is not None:
        dest=a.stage
        need(dest.is_absolute() and dest==dest.resolve() and not os.path.lexists(dest),"new canonical private stage only")
        os.umask(0o077)
        dest.mkdir(mode=0o700)
        for name,b in {**files,"candidate.json":json.dumps(report,sort_keys=True,separators=(",",":")).encode()+b"\n"}.items():
            with (dest/name).open("xb") as io:
                io.write(b)
                io.flush()
                os.fsync(io.fileno())
    print(json.dumps(report,sort_keys=True,separators=(",",":")))
if __name__=="__main__":main()
