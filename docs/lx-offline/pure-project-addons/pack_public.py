"""Build small, fixed, licensed read-only LX Project add-ons from official wheels."""
from __future__ import annotations

import argparse
import base64
import csv
from email.parser import BytesParser
from hashlib import sha256
from io import BytesIO, StringIO
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED, ZipInfo

HERE=Path(__file__).resolve().parent
MIB=1<<20
REPO="Unjuno/Lx"
BRANCH="refs/heads/lx-v8-pure-ports-20261220"
BASE="98cffe2a60b07cf39cd17a24a11cbf88d947025e"
PKG_ARCHIVE_CAP=256*1024
HEX=re.compile(r'[0-9a-f]{64}\Z')
SLUG=re.compile(r'[a-z0-9][a-z0-9.-]{0,47}\Z')

def need(condition,message):
    if not condition: raise ValueError(message)

def digest(data):
    return sha256(data).hexdigest()

def fixed_path(name):
    p=PurePosixPath(name)
    need(type(name) is str and re.fullmatch(r'[A-Za-z0-9_.+/-]+',name) is not None and
         not p.is_absolute() and str(p)==name and ".." not in p.parts,
         "unsafe package member name")
    return p

def read(path,limit):
    p=path.lstat()
    need(stat.S_ISREG(p.st_mode) and 0<=p.st_size<=limit, "must use a bounded ordinary file")
    with path.open('rb') as f:
        data=f.read(limit+1)
    need(len(data)==p.st_size, "input changed")
    return data

def bound(data,size,sha):
    need(type(size) is int and size>=0 and HEX.fullmatch(sha) is not None and
         len(data)==size and digest(data)==sha,"fixed source identity does not match")
    return data

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("fixed release URL must not redirect")

def active_run(env,event):
    expected={"GITHUB_ACTIONS":"true","RUNNER_ENVIRONMENT":"github-hosted","GITHUB_REPOSITORY":REPO,
              "GITHUB_EVENT_NAME":"push","GITHUB_RUN_ATTEMPT":"1","GITHUB_REF":BRANCH,
              "GITHUB_JOB":"test-addons"}
    return (all(env.get(k)==v for k,v in expected.items()) and event.get("ref")==BRANCH and
            event.get("before")==BASE and event.get("after")==env.get("GITHUB_SHA") and
            re.fullmatch(r'[0-9a-f]{40}',env.get("GITHUB_SHA","")) is not None and
            all(event.get(k) is False for k in ('created','deleted','forced')))

def download(opener,pin):
    url=urlsplit(pin["url"])
    need(url.scheme=="https" and url.netloc=="files.pythonhosted.org" and not url.query and
         not url.fragment and re.fullmatch(r'/packages/[0-9a-f]{2}/[0-9a-f]{2}/[0-9a-f]{60}/[^/]+\.whl',url.path) and
         url.path.rsplit('/',1)[1]==pin["file"],"not a fixed canonical public wheel")
    with opener.open(Request(url.geturl(),headers={"User-Agent":"Lx pinned pure project profiles",
         "Accept-Encoding":"identity"}),timeout=12) as transport:
        need(transport.status==200 and transport.headers.get("Content-Length")==str(pin["bytes"]) and
             transport.headers.get("Content-Encoding","identity")=="identity","inexact wheel response")
        data=transport.read(pin["bytes"])
        need(len(data)==pin["bytes"],"incomplete bounded wheel body")
    return bound(data,pin["bytes"],pin["sha256"])

def selected_wheel(raw,pin):
    need(type(pin['members']) is dict and 0<len(pin['members'])<=180,"wrong wheel member lock")
    with ZipFile(BytesIO(raw)) as archive:
        entries=archive.infolist()
        need(0<len(entries)<=250 and sum(i.file_size for i in entries)<=2*MIB,"wheel expanded size")
        ns={i.filename:i for i in entries}
        need(len(ns)==len(entries),"ambiguous wheel entries")
        for i in entries:
            fixed_path(i.filename.rstrip('/'))
            need(i.compress_type in (ZIP_STORED,ZIP_DEFLATED) and not i.flag_bits&1 and
                 not stat.S_ISLNK(i.external_attr>>16),"unsupported wheel member encoding")
        dist=pin["dist_info"]
        need(re.fullmatch(r'[A-Za-z0-9_.+-]+\.dist-info',dist),"bad release metadata location")
        records=archive.read(ns[dist+'/RECORD']).decode()
        record={}
        for row in csv.reader(StringIO(records)):
            need(len(row)==3 and row[0] not in record,"ambiguous wheel RECORD")
            fixed_path(row[0])
            record[row[0]]=row[1:]
        meta=BytesParser().parsebytes(archive.read(ns[dist+'/METADATA']))
        mode=BytesParser().parsebytes(archive.read(ns[dist+'/WHEEL']))
        need(meta['Name'].lower().replace('_','-')==pin['distribution'].lower().replace('_','-') and
             meta['Version']==pin['version'] and mode['Root-Is-Purelib']=='true' and mode.get_all('Tag') and
             all(v.endswith('-none-any') for v in mode.get_all('Tag')), "need the exact pure runtime release")
        placed={}
        licenses=0
        for name,row in sorted(pin['members'].items()):
            namep=fixed_path(name)
            destination=row["dest"]
            dp=fixed_path(destination)
            if namep.parts[0]==dist:
                license_file=("license" in namep.name.lower() or "copying" in namep.name.lower())
                need(namep.name in ('METADATA','WHEEL','top_level.txt') or license_file,"unexpected metadata")
            else:
                license_file=False
                need(namep.parts[0] in pin['packages'] and
                     (namep.suffix in ('.py','.pyi') or namep.name=='py.typed'), "not pure runtime source")
            need((dp==namep or (license_file and dp.suffix=='.txt')) and destination not in placed,
                 "unsupported package projection")
            info=ns[name]; rec=record.get(name)
            need(not info.is_dir() and info.file_size==row["bytes"] and info.file_size<=512*1024 and
                 rec is not None and rec[1]==str(row["bytes"]), "unrecorded wheel member")
            data=bound(archive.read(info),row["bytes"],row["sha256"])
            want='sha256='+base64.urlsafe_b64encode(sha256(data).digest()).decode().rstrip('=')
            need(rec[0]==want, "wheel source differs from RECORD")
            placed[destination]=data
            licenses+=int(license_file)
        need(licenses>0,"license required")
        return placed

def combine(target,prof,verified,lock):
    need(SLUG.fullmatch(prof),"unexpected fixed profile")
    case_path=HERE/'cases'/prof
    cfg=lock['profiles'][prof]
    need(set(cfg)=={"wheels","inputs","source","embed_guest"} and type(cfg["embed_guest"]) is bool,"profile shape")
    guest={}
    entries={}
    for key in cfg['wheels']:
        adding=verified[key]
        need(not set(adding)&entries.keys(),"overlapping project dependency")
        entries.update(adding)
    for n,[size,sha] in cfg['inputs'].items():
        fixed_path(n);need('/' not in n and n not in entries and n not in ('guest.py','verify.py','case.json','project.zip'),
                           "project extras are limited to the named inputs")
        entries[n]=bound(read(case_path/n,size),size,sha)
    for n,[size,sha] in cfg['source'].items():
        need(n in ('guest.py','verify.py'),"unexpected executable entry")
        payload=bound(read(case_path/n,size),size,sha)
        compile(payload,n,'exec')
        guest[n]=payload
    if cfg["embed_guest"]: entries["guest.py"]=guest["guest.py"]
    need(len(guest)==2 and 0<len(entries)<=300 and sum(map(len,entries.values()))<=2*MIB,"project footprint")
    f=BytesIO()
    with ZipFile(f,'w',compression=ZIP_DEFLATED,compresslevel=6) as out:
        for n,data in sorted(entries.items()):
            info=ZipInfo(n)
            info.create_system=3
            info.external_attr=0o100644<<16
            info.compress_type=ZIP_DEFLATED
            out.writestr(info,data,compresslevel=6)
    raw=f.getvalue()
    need(0<len(raw)<=PKG_ARCHIVE_CAP,"outside existing read-only project ZIP capacity")
    with ZipFile(BytesIO(raw),'r') as z:
        need(z.testzip() is None and {n:z.read(n) for n in z.namelist()}==entries,"repack self-check")
    case=target/prof
    case.mkdir(mode=0o700)
    declared=dict(cfg['source'])
    declared['project.zip']=[len(raw),digest(raw)]
    for n,data in {'project.zip':raw,**guest}.items():
        with (case/n).open('xb') as f:f.write(data)
    return {"schema":"lx.pure-port.v1","case":prof,"files":declared,
            "material":{"provenance":"official-wheel-bytes-RECORD-and-source-locked",
              "distributions":[[lock['wheels'][k]['distribution'],lock['wheels'][k]['version']] for k in cfg['wheels']]}}

def load_lock():
    lock=json.loads(read(HERE/'profile-lock.json',64*1024))
    need(set(lock)=={'schema','wheels','profiles'} and lock['schema']=='lx.public-pure-port-lock.v1', 'lock schema')
    need(0<len(lock['wheels'])<=6 and 0<len(lock['profiles'])<=5,"operation scope")
    total=0
    for k,p in lock['wheels'].items():
        need(SLUG.fullmatch(k) and type(p['bytes']) is int and 0<p['bytes']<=256*1024 and
             HEX.fullmatch(p['sha256']) and len(p['file'])<=100 and Path(p['file']).name==p['file'] and
             p['file'].endswith('.whl'),"pinned wheel declaration")
        total+=p['bytes']
    need(total<=2*MIB and {k for p in lock['profiles'].values() for k in p['wheels']}==set(lock['wheels']),
         "fixed total or orphan wheel")
    return lock

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    take=p.add_mutually_exclusive_group(required=True)
    take.add_argument("--wheels",type=Path,help="existing exact wheel directory (offline)")
    take.add_argument("--ci-official-wheels",action="store_true")
    action=p.parse_args()
    os.umask(0o077)
    lock=load_lock()
    verified={}
    if action.ci_official_wheels:
        env=os.environ
        need(active_run(env,json.loads(read(Path(env["GITHUB_EVENT_PATH"]),512*1024))),"not the scoped CI attempt")
        opener=build_opener(ProxyHandler({}),NoRedirect())
    for key,pin in sorted(lock['wheels'].items()):
        raw=(download(opener,pin) if action.ci_official_wheels else
             bound(read(action.wheels/pin['file'],pin['bytes']),pin['bytes'],pin['sha256']))
        verified[key]=selected_wheel(raw,pin)
    action.output.mkdir(mode=0o700)
    for name in sorted(lock['profiles']):
        profile=combine(action.output,name,verified,lock)
        with (action.output/name/'case.json').open('x',encoding='utf-8') as f:
            json.dump(profile,f,sort_keys=True,indent=2);f.write('\n')
        print(json.dumps({"profile":name,"project_sha256":profile['files']['project.zip'][1],
                          "project_bytes":profile['files']['project.zip'][0]},sort_keys=True),flush=True)

if __name__=="__main__":
    main()
