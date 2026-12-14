"""Rebuild an explicitly pinned Linux CPU scientific package tree offline.

Only fixed wheel files, verified sizes and SHA-256, CPython 3.12/Linux x86_64.
No sdists, network access, overwrite or guest installation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from urllib.parse import urlsplit,unquote

HERE=Path(__file__).resolve().parents[1]/"recovery/linux-cpu"
HASH=re.compile(r"[0-9a-f]{64}")
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
VERSION=re.compile(r"[A-Za-z0-9][A-Za-z0-9.+!-]*")
FILE=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.+-]*[.]whl")

def sha(path):
    with Path(path).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def pins():
    boot=json.loads((HERE/"pip-lock.json").read_text())
    rows=json.loads((HERE/"wheel-lock.json").read_text())
    seen=set();names=set()
    if not isinstance(rows,list) or not 1<=len(rows)<=128:raise ValueError("invalid lock size")
    for r in [boot,*rows]:
        if set(r)!={"name","version","filename","url","bytes","sha256"} or not NAME.fullmatch(r["name"]) or not VERSION.fullmatch(r["version"]) or not FILE.fullmatch(r["filename"]) or not HASH.fullmatch(r["sha256"]) or type(r["bytes"]) is not int or not 1<=r["bytes"]<=600*1024*1024:
            raise ValueError("invalid wheel pin")
        u=urlsplit(r["url"])
        if u.scheme!="https" or u.netloc!=u.hostname or u.hostname not in ("files.pythonhosted.org","download-r2.pytorch.org") or u.query or u.fragment or unquote(u.path.rsplit("/",1)[-1])!=r["filename"]:
            raise ValueError("invalid wheel origin")
        name=re.sub(r"[-_.]+","-",r["name"]).lower()
        if name in names or r["filename"] in seen:raise ValueError("duplicate wheel pin")
        names.add(name);seen.add(r["filename"])
    if boot["name"]!="pip":raise ValueError("unexpected installer")
    return boot,rows

def verify_pin(folder,pin):
    p=Path(folder)/pin["filename"]
    if p.is_symlink() or not p.is_file() or p.stat().st_size!=pin["bytes"] or sha(p)!=pin["sha256"]:
        raise ValueError("wheel identity mismatch: "+pin["filename"])
    return p.resolve()

def tree_manifest(root):
    """Hash ordinary installed files; no symlinks or ignored payload files."""
    root=Path(root)
    if root.is_symlink() or not root.is_dir():raise ValueError("invalid package tree")
    rows=[];size=0
    for base,dirs,files in os.walk(root,followlinks=False):
        for n in dirs:
            if (Path(base)/n).is_symlink():raise ValueError("package symlink")
        for n in files:
            p=Path(base)/n
            if p.is_symlink() or not p.is_file():raise ValueError("nonregular package file")
            length=p.stat().st_size;size+=length
            rows.append({"path":p.relative_to(root).as_posix(),"bytes":length,"sha256":sha(p)})
            if len(rows)>100000 or size>4*1024**3:raise ValueError("package tree capacity")
    rows.sort(key=lambda x:x["path"])
    return {"files":len(rows),"bytes":size,"tree_sha256":hashlib.sha256(canonical(rows).encode()).hexdigest()}

def verify_versions(root,rows):
    from importlib.metadata import distributions
    def norm(x):return re.sub(r"[-_.]+","-",x).lower()
    actual={}
    for d in distributions(path=[str(root)]):
        n=norm(d.metadata["Name"])
        if n in actual:raise ValueError("duplicate installed distribution")
        actual[n]=d.version
    if actual!={norm(r["name"]):r["version"] for r in rows}:
        raise ValueError("installed distribution set differs from lock")
    return actual

def host_contract():
    if platform.system()!="Linux" or platform.machine()!="x86_64" or sys.version_info[:2]!=(3,12):
        raise ValueError("requires Linux x86_64 CPython 3.12")
    return {"python":platform.python_version(),"machine":platform.machine(),"libc":list(platform.libc_ver())}

def lock_identity():
    boot,rows=pins()
    return hashlib.sha256(canonical([boot,rows]).encode()).hexdigest()

def fetch_locked(wheel_dir,bootstrap_dir):
    """Explicit download of exact reviewed wheels; no installs or resolution."""
    boot,rows=pins();count=0;total=0
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl):
            raise ValueError("wheel redirect rejected")
    opener=urllib.request.build_opener(NoRedirect())
    for folder,r in [(Path(bootstrap_dir),boot),*((Path(wheel_dir),x) for x in rows)]:
        folder.mkdir(parents=True,exist_ok=True)
        dest=folder/r["filename"]
        if os.path.lexists(dest):verify_pin(folder,r)
        else:
            fd,tmp=tempfile.mkstemp(prefix=".lx-wheel-",dir=folder)
            try:
                with os.fdopen(fd,"wb") as out,opener.open(r["url"],timeout=30) as f:
                    h=hashlib.sha256();n=0
                    while chunk:=f.read(1024*1024):
                        n+=len(chunk)
                        if n>r["bytes"]:raise ValueError("wheel length mismatch")
                        h.update(chunk);out.write(chunk)
                    if n!=r["bytes"] or h.hexdigest()!=r["sha256"]:raise ValueError("wheel identity mismatch")
                    out.flush();os.fsync(out.fileno())
                os.link(tmp,dest)
            finally:os.unlink(tmp)
            verify_pin(folder,r)
        count+=1;total+=r["bytes"]
    return {"wheel_count_including_bootstrap":count,"bytes":total,"lock_sha256":lock_identity()}

def prepare(wheel_dir,bootstrap_dir,home):
    host=host_contract();home=Path(home).absolute()
    boot,rows=pins();pip=verify_pin(bootstrap_dir,boot)
    # Resolve exact verified wheel paths; no external index, no dependency
    # resolution at installation. The full closure was resolved beforehand.
    wheels=[verify_pin(wheel_dir,r) for r in rows]
    home.mkdir(mode=0o700)
    try:
        package_dir=home/"packages"
        req=home/"requirements.lock"
        req.write_text("".join(r["name"]+"=="+r["version"]+" --hash=sha256:"+r["sha256"]+"\n" for r in rows))
        env={"PATH":"/usr/bin:/bin","HOME":str(home),"PYTHONPATH":str(pip),"PIP_DISABLE_PIP_VERSION_CHECK":"1",
             "PIP_CONFIG_FILE":os.devnull,"LANG":"C.UTF-8"}
        subprocess.run([sys.executable,"-S","-m","pip","--isolated","install","--no-index",
                        "--find-links",str(Path(wheel_dir).resolve()),"--require-hashes","--only-binary=:all:",
                        "--no-compile","--no-input","--target",str(package_dir),"-r",str(req)],
                        env=env,check=True,stdout=subprocess.DEVNULL)
        installed=verify_versions(package_dir,rows)
        record={"schema":"lx.linux_cpu_install/v1","profile":"linux-cpu-v1","host":host,
                "lock_sha256":lock_identity(),"packages":installed,**tree_manifest(package_dir)}
        (home/"installation.json").write_text(json.dumps(record,indent=2,sort_keys=True)+"\n")
        return record
    except BaseException:
        # Preserve an incomplete newly created directory for diagnosis. It has
        # no accepted installation record and cannot run a job.
        raise

def verify_home(home):
    home=Path(home).resolve()
    record=json.loads((home/"installation.json").read_text())
    expected={"schema":"lx.linux_cpu_install/v1","profile":"linux-cpu-v1","host":host_contract(),
              "lock_sha256":lock_identity(),"packages":verify_versions(home/"packages",pins()[1]),
              **tree_manifest(home/"packages")}
    if record!=expected:raise ValueError("installed runtime identity mismatch")
    return record

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("prepare");a.add_argument("--wheel-dir",type=Path,required=True);a.add_argument("--bootstrap-dir",type=Path,required=True);a.add_argument("--home",type=Path,required=True)
    a=sub.add_parser("verify");a.add_argument("--home",type=Path,required=True)
    a=sub.add_parser("fetch");a.add_argument("--wheel-dir",type=Path,required=True);a.add_argument("--bootstrap-dir",type=Path,required=True)
    a=p.parse_args()
    out=prepare(a.wheel_dir,a.bootstrap_dir,a.home) if a.command=="prepare" else verify_home(a.home) if a.command=="verify" else fetch_locked(a.wheel_dir,a.bootstrap_dir)
    print(json.dumps(out,indent=2,sort_keys=True))
