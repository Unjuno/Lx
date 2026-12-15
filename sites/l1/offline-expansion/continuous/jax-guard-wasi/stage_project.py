"""Recreate the exact JAX-only diagnostic ZIP from two local pinned checkouts."""
import hashlib,json,sys,zipfile
from pathlib import Path
SHA=lambda b:hashlib.sha256(b).hexdigest()
JAX_REVISION="c8032a9904eeb2410995425f817929f507fe22d5"
TYPING_REVISION="f29cd28d8ed7642cafb1d18daf5aa41be6a5c0aa"
PROJECT="e16c5a09ea4d393e91fdf6bb3a84dc0911d77fb970a72d911798b76181460a17"
PINS={
 "jax/__init__.py":"ae3bac4ad3fabec490ef7904a690897578b3f996",
 "jax/_src/__init__.py":"60afaf5a8da1b6321f6896d22c92a8005f264c45",
 "jax/_src/cloud_tpu_init.py":"0539e4253063a805df7583c9b41b6b7dca70403d",
 "jax/_src/config.py":"cf6a07834a107bd554f898ae941c1361fe2425c9",
 "jax/_src/lib/__init__.py":"7933bb769733b6fc3dae05718b1d816ca5d8d84b",
 "jax/version.py":"13df5f00a11be58201b873e1d4da336f817212b0",
 "jaxlib/init.py":"e1404565419b66aa0fb641f87c6cef84acab4c65",
 "LICENSE":"d645695673349e3947e8e5ae42332d0ac3164cd7",
}
TYPING={"src/typing_extensions.py":"ced78373258ef307c9a94ef15286e6da359e7a80",
        "LICENSE":"f26bcf4d2de6eb136e31006ca3ab447d5e488adf"}
def checked(path,want):
    b=path.read_bytes()
    if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=want:
        raise ValueError("wrong upstream bytes: "+str(path))
    return b
def main(jax,typing,target):
    a={n:checked(jax/n,d) for n,d in PINS.items()}
    a["licenses/jax.txt"]=a.pop("LICENSE")
    a["jaxlib/__init__.py"]=a.pop("jaxlib/init.py")
    # Match JAX_RELEASE's pinned original package generation; no substitute implementation.
    key=b"_release_version: str | None = None"
    if a["jax/version.py"].count(key)!=2:raise ValueError("unexpected version template")
    a["jax/version.py"]=a["jax/version.py"].replace(key,b"_release_version: str = '0.5.3'")
    a["jaxlib/version.py"]=a["jax/version.py"]
    a.update({"typing_extensions.py":checked(typing/"src/typing_extensions.py",TYPING["src/typing_extensions.py"]),
              "licenses/typing_extensions.txt":checked(typing/"LICENSE",TYPING["LICENSE"])})
    manifest=json.loads(Path(__file__).with_name("project-manifest.json").read_text())
    if {n:dict(bytes=len(v),sha256=SHA(v)) for n,v in a.items()}!=manifest:raise ValueError("input manifest")
    with zipfile.ZipFile(target,"x") as z:
        for n,v in sorted(a.items()):
            i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16
            z.writestr(i,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    actual=SHA(target.read_bytes())
    if actual!=PROJECT:raise ValueError("archive encoding differs: "+actual)
    print(actual)
if __name__=="__main__":
    if len(sys.argv)!=4:sys.exit("stage_project.py JAX_SOURCE TYPING_EXTENSIONS_SOURCE PROJECT_ZIP")
    main(*map(Path,sys.argv[1:]))
