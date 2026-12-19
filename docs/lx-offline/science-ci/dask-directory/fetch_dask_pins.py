#!/usr/bin/env python3
"""Fetch only the nine immutable official files for the fixed GitHub CI test."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import os
import re
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

HERE=Path(__file__).resolve().parent
LOCK=HERE.parents[1]/'legacy-dask-sync'/'public-wheel-pins.json'
LOCK_SHA='184f895cdd0b08aea7b03535076b7e3d2af0d5bbf4eb00a0a507f10ebfc61b4e'
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def need(ok, message):
    if not ok:
        raise ValueError(message)

def official_lock():
    with LOCK.open('rb') as f:
        data=f.read(4097)
    need(len(data)<=4096 and sha256(data).hexdigest()==LOCK_SHA,'official lock differs')
    rows=json.loads(data)
    need(len(rows)==9 and sum(v['bytes'] for v in rows)==2917916,'fixed number and total')
    names=set()
    for row in rows:
        n=row['filename']
        u=urlsplit(row['url'])
        need(re.fullmatch(r'[A-Za-z0-9_.-]+\.whl',n) and n not in names,'wheel filename')
        need(u.scheme=='https' and u.netloc=='files.pythonhosted.org' and
             u.path.startswith('/packages/') and u.path.endswith('/'+n) and
             not u.query and not u.fragment,'public distribution URL')
        need(0<row['bytes']<=1_600_000 and re.fullmatch(r'[0-9a-f]{64}',row['sha256']),'wheel bounds')
        names.add(n)
    return rows

def prepare(rows,out):
    need(not os.path.lexists(out),'wheel output directory exists')
    opener=build_opener(NoRedirect)
    inspected={}
    for row in rows:
        # One public GET per exact URL, no login, pip resolution, retries,
        # or fallback. Do not publish or install the inputs.
        with opener.open(Request(row['url'],headers={'Accept-Encoding':'identity'}),timeout=12) as r:
            need(r.status==200 and r.url==row['url'],'unexpected source response')
            data=r.read(row['bytes']+1)
        need(len(data)==row['bytes'] and sha256(data).hexdigest()==row['sha256'],
             'wheel length/hash differs: '+row['filename'])
        inspected[row['filename']]=data
    out.mkdir(mode=0o700)
    for n,data in inspected.items():
        with os.fdopen(os.open(out/n,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as f:
            f.write(data)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    options=cli.add_mutually_exclusive_group(required=True)
    options.add_argument('--check-lock',action='store_true')
    options.add_argument('--fetch-fixed',type=Path,metavar='NEW_DIR')
    args=cli.parse_args()
    spec=official_lock()
    if args.fetch_fixed:
        prepare(spec,args.fetch_fixed)
    print(json.dumps({'official_wheel_count':len(spec),'official_bytes':sum(row['bytes'] for row in spec),
                      'downloaded':len(spec) if args.fetch_fixed else 0},sort_keys=True))
