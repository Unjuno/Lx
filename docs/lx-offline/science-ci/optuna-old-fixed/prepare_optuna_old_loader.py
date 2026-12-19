#!/usr/bin/env python3
"""Build the fixed old Optuna CI loader from public v68, without network or a guest."""
from hashlib import sha1, sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import stat
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
LOADER = "fixtures/site-wasi/site-wasi-runtime.mjs"
SOURCES = [
    (REPO / "recovery/v61/source" / LOADER, 8193, "c7c5b9a05fbd2e0a825417c1e3d6e9c5e99ac5c5"),
    (REPO / "recovery/v67/import.patch", 21646, "70fdcda58d9b0e6364776ba8c4ef4e66d83a5dc0"),
    (REPO / "recovery/v68/ops.patch", 8168, "cf8583ba5e4dbcfa0ecccdd864ae09059f93c215"),
]
V68 = "e53acaab2afee0e08755fb7eaad051e072429b76"

def blob(v):
    return sha1(f'blob {len(v)}\0'.encode()+v).hexdigest()

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def get(source, size, digest):
    st=source.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_size==size, 'unexpected public source type or length')
    with source.open('rb') as f:
        data=f.read(size+1)
    need(len(data)==size and blob(data)==digest, 'unexpected public source Git blob')
    return data

def make():
    base,v67,v68=(get(*x) for x in SOURCES)
    with TemporaryDirectory(prefix='lx-optuna-old-public-v68-') as temp:
        f=Path(temp)/LOADER
        f.parent.mkdir(parents=True)
        f.write_bytes(base)
        for patch,wanted in [(v67,'d497b7a594f2a7de568414ea6e7a32bdf1ec504c'),(v68,V68)]:
            subprocess.run(['git','apply','--include='+LOADER,'-'],cwd=temp,
                           input=patch,check=True,timeout=5)
            need(blob(f.read_bytes())==wanted,'v68 loader patch result')
        raw=f.read_bytes()
    # Only the generated module admits this old fixed project. The published
    # v68 loader, ASE, Dask and the runtime APIs are unchanged.
    changes=(
        (b'PreopenDirectory, Directory} from',b'PreopenDirectory, Directory, OpenDirectory, wasi as wasiTypes} from'),
        (b'const allow=', b"import {admitOldOptuna} from './optuna_old_gate.mjs';\nimport {protectDaskMount as protectReadOnlyMount} from './readonly_support.mjs';\nconst allow="),
        (b'dependencyFiles,dependencyBootstrap,artifact}={})=>{',
         b'dependencyFiles,dependencyBootstrap,artifact,optunaOldFixture}={})=>{'),
        (b'  const out=collect(4000),err=collect(2000);',
         b'  const optunaOldCi=optunaOldFixture===undefined?null:admitOldOptuna(code,{fuel,workspaceFiles,datasetBytes,projectFiles,dependencyFiles,dependencyBootstrap,artifact,optunaOldFixture});\n'
         b'  const out=collect(4000),err=collect(2000);'),
        (b"  const env=['PYTHON_COLORS=0'",
         b"  if(optunaOldCi){\n"
         b"   fds.push(protectReadOnlyMount(new PreopenDirectory('/work',entries(optunaOldCi.files)),OpenDirectory,wasiTypes));\n"
         b"   fds.push(protectReadOnlyMount(new PreopenDirectory('/lx-deps',entries(optunaOldCi.tree)),OpenDirectory,wasiTypes));\n"
         b"  }\n  const env=['PYTHON_COLORS=0'"),
    )
    for old,new in changes:
        need(raw.count(old)==1,'unexpected integration context')
        raw=raw.replace(old,new,1)
    return raw

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('new_dir',type=Path)
    dst=p.parse_args().new_dir
    loader=make()
    dst.mkdir(mode=0o700)
    f=dst/'optuna-old-ci-runtime.mjs'
    with f.open('xb') as out:
        out.write(loader)
    f.chmod(0o600)
    print(json.dumps({'baseline_v68_loader_git_blob':V68,'optuna_old_ci_loader_sha256':sha256(loader).hexdigest(),
                      'optuna_old_ci_loader_bytes':len(loader),'wasi_executions':0},sort_keys=True))
