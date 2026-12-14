"""Additive, hash-pinned science extension of the reviewed local Linux CPU profile.

The original 51-wheel environment and adapter remain byte-unmodified.
A separate installation and build-pinned ledger use the same explicit
reviewed-source, synchronous execution contract. No remote or automatic route.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import subprocess
import sys
import uuid
import tempfile
import urllib.request
from urllib.parse import urlsplit,unquote

from linux_cpu_setup import (HERE, HASH, NAME, VERSION, FILE, pins as base_pins,
    verify_pin, verify_versions, tree_manifest, host_contract, canonical, sha)
from linux_cpu import Ledger, PROFILE
from portable_plan import load_json

INSTALL_SCHEMA="lx.linux_cpu_science_install/v1"
VARIANT="science-plus"

def norm(x):return re.sub(r"[-_.]+","-",x).lower()

def pins():
    boot,base=base_pins()
    extra=load_json(HERE/"science-extra-lock.json")
    if not isinstance(extra,list) or not 1<=len(extra)<=128:raise ValueError("invalid extension lock count")
    names={norm(r["name"]) for r in [boot,*base]}
    files={r["filename"] for r in [boot,*base]}
    for r in extra:
        if (not isinstance(r,dict) or set(r)!={"name","version","filename","url","bytes","sha256"} or
            not all(isinstance(r[k],str) for k in ("name","version","filename","url","sha256")) or
            not NAME.fullmatch(r["name"]) or not VERSION.fullmatch(r["version"]) or
            not FILE.fullmatch(r["filename"]) or not HASH.fullmatch(r["sha256"]) or
            type(r["bytes"]) is not int or not 1<=r["bytes"]<=600*1024*1024):
            raise ValueError("invalid extension wheel pin")
        u=urlsplit(r["url"])
        if (u.scheme!="https" or u.netloc!="files.pythonhosted.org" or u.query or u.fragment or
            unquote(u.path.rsplit("/",1)[-1])!=r["filename"]):
            raise ValueError("invalid extension wheel URL")
        n=norm(r["name"])
        if n in names or r["filename"] in files:raise ValueError("extension would replace a base wheel")
        names.add(n);files.add(r["filename"])
    rows=sorted([*base,*extra],key=lambda x:norm(x["name"]))
    if len(rows)>128:raise ValueError("combined wheel count exceeds 128")
    return boot,rows

def lock_sha():
    boot,rows=pins()
    return hashlib.sha256(canonical([boot,rows]).encode()).hexdigest()

def record(home):
    _,rows=pins()
    return {"schema":INSTALL_SCHEMA,"profile":PROFILE,"variant":VARIANT,"host":host_contract(),
            "lock_sha256":lock_sha(),"packages":verify_versions(Path(home)/"packages",rows),
            **tree_manifest(Path(home)/"packages")}

def fetch_locked(wheel_dir,bootstrap_dir):
    """Fetch the exact base and additional pins explicitly, without installing."""
    from linux_cpu_setup import fetch_locked as fetch_base
    fetch_base(wheel_dir,bootstrap_dir)
    _,rows=pins()
    folder=Path(wheel_dir);folder.mkdir(parents=True,exist_ok=True)
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl):
            raise ValueError("wheel redirect rejected")
    opener=urllib.request.build_opener(NoRedirect())
    for r in rows:
        dest=folder/r["filename"]
        if os.path.lexists(dest):verify_pin(folder,r);continue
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
    boot,_=pins()
    return {"package_wheels":len(rows),"wheel_count_including_bootstrap":len(rows)+1,
            "bytes":sum(r["bytes"] for r in [boot,*rows]),"lock_sha256":lock_sha()}

def prepare(wheel_dir,bootstrap_dir,home):
    host_contract();home=Path(home).absolute()
    boot,rows=pins()
    pip=verify_pin(bootstrap_dir,boot)
    wheels=[verify_pin(wheel_dir,r) for r in rows]
    home.mkdir(mode=0o700)
    req=home/"requirements.lock"
    req.write_text("".join(r["name"]+"=="+r["version"]+" --hash=sha256:"+r["sha256"]+"\n" for r in rows))
    env={"PATH":"/usr/bin:/bin","HOME":str(home),"PYTHONPATH":str(pip),
         "PIP_DISABLE_PIP_VERSION_CHECK":"1","PIP_CONFIG_FILE":os.devnull,"LANG":"C.UTF-8"}
    subprocess.run([sys.executable,"-S","-m","pip","--isolated","install","--no-index",
        "--find-links",str(Path(wheel_dir).resolve()),"--require-hashes","--only-binary=:all:",
        "--no-compile","--no-input","--target",str(home/"packages"),"-r",str(req)],
        env=env,check=True,stdout=subprocess.DEVNULL)
    out=record(home)
    with (home/"installation.json").open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.write("\n")
    return out

def verify_home(home):
    home=Path(home).resolve()
    actual=load_json(home/"installation.json")
    expected=record(home)
    if actual!=expected:raise ValueError("science installation identity mismatch")
    return expected

def identity(home):
    from linux_cpu import PYTHON,BWRAP,PRLIMIT
    installation=verify_home(home)
    binaries={p:sha(p) for p in (PYTHON,BWRAP,PRLIMIT)}
    sources={n:sha(Path(__file__).with_name(n)) for n in ("linux_cpu_setup.py","linux_cpu.py","native_engine.py","linux_cpu_science.py")}
    details={"profile":PROFILE,"variant":VARIANT,"installation":installation,"host_binaries":binaries,
             "adapter_sources":sources,"execution_contract":"linux-cpu-v1",
             "trusted_local_code_only":True,"automatic_fallback":False,"aggregate_memory_cap":False}
    return hashlib.sha256(canonical(details).encode()).hexdigest(),details

class ScienceLedger(Ledger):
    """Reuse original run/result/export without altering its build identity."""
    def __init__(self,home,db,create=False,read_only=False):
        if read_only:
            if create:raise ValueError("cannot create read-only ledger")
            super().__init__(None,db,create=False,read_only=True)
            return
        self.home=Path(home).resolve();self.path=Path(db).absolute();self.read_only=False
        self.build,self.details=identity(home)
        if create:
            fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        info=self.path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode&0o077:
            raise ValueError("private regular ledger required")
        self.db=sqlite3.connect(self.path.as_uri()+"?mode=rw",uri=True,timeout=10)
        self.db.row_factory=sqlite3.Row;self.db.execute("PRAGMA synchronous=FULL")
        try:
            if create:
                self.db.executescript("""
                CREATE TABLE identity(id INTEGER PRIMARY KEY CHECK(id=1),origin TEXT NOT NULL,build TEXT NOT NULL);
                CREATE TABLE jobs(job_id TEXT PRIMARY KEY,request_id TEXT UNIQUE NOT NULL,fingerprint TEXT NOT NULL,
                  manifest TEXT NOT NULL,state TEXT NOT NULL,attempt_id TEXT NOT NULL,
                  result TEXT,result_sha TEXT,CHECK(state IN ('running','succeeded','failed')));
                CREATE UNIQUE INDEX one_running ON jobs(state) WHERE state='running';
                CREATE TABLE blobs(sha TEXT PRIMARY KEY,data BLOB NOT NULL);
                """)
                with self.tx():self.db.execute("INSERT INTO identity VALUES(1,?,?)",("local-linux:"+uuid.uuid4().hex,self.build))
            r=self.db.execute("SELECT origin,build FROM identity WHERE id=1").fetchone()
            if r is None or r["build"]!=self.build or not re.fullmatch(r"local-linux:[0-9a-f]{32}",r["origin"]):
                raise ValueError("science runtime build changed")
            self.origin=r["origin"]
        except BaseException:self.db.close();raise

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--home",type=Path)
    sub=p.add_subparsers(dest="command",required=True)
    a=sub.add_parser("prepare");a.add_argument("--wheel-dir",type=Path,required=True);a.add_argument("--bootstrap-dir",type=Path,required=True)
    a=sub.add_parser("fetch");a.add_argument("--wheel-dir",type=Path,required=True);a.add_argument("--bootstrap-dir",type=Path,required=True)
    sub.add_parser("verify")
    a=sub.add_parser("init");a.add_argument("db",type=Path)
    a=sub.add_parser("run");a.add_argument("db",type=Path);a.add_argument("request",type=Path);a.add_argument("--reviewed-local-source",action="store_true",required=True)
    a=p.parse_args()
    if a.command!="fetch" and a.home is None:p.error("--home required")
    if a.command=="fetch":out=fetch_locked(a.wheel_dir,a.bootstrap_dir)
    elif a.command=="prepare":out=prepare(a.wheel_dir,a.bootstrap_dir,a.home)
    elif a.command=="verify":out=verify_home(a.home)
    else:
        j=ScienceLedger(a.home,a.db,create=a.command=="init")
        try:
            if a.command=="init":out={"profile":PROFILE,"variant":VARIANT,"origin":j.origin,"runtime_build":j.build,"capabilities":j.details}
            else:out=j.run(load_json(a.request),a.request.resolve().parent)
        finally:j.close()
    print(json.dumps(out,indent=2,sort_keys=True,ensure_ascii=False))
    return 0 if out.get("state") in (None,"succeeded") else 1 if out.get("state")=="failed" else 3

if __name__=="__main__":raise SystemExit(main())
