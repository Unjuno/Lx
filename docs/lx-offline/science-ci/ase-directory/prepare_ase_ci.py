#!/usr/bin/env python3
"""Assemble the exact public v68-based, fixture-only ASE CI inputs, offline."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import struct
from zipfile import ZipFile, ZipInfo, ZIP_STORED

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
WHEEL = (2_951_559, 'f9a5295e1154da355af04726d001fa76a311c076616d98e49cd9f34fc3afe188')
DIR = (1_008_949, '075c7081831df5d277256baaf96b4238c9b95c5aa845d38b5ca53a908d35b216')
PROJECT = (1472, 'fca40891063f4dac3b9c034a51f3c67fc444b9e6c1c0260783ddf55fbd570503')
CLOSURE = (10056, '473e127a264da427aa32c7c14a2ad9a1618cc4dee65bc8f9bdc569e01b98530e')
SOURCE = (1338, '3ca64ff6665d329d54140d2b2db966d293dea671915fa1652f2a42fa8cd01419')
BOOTSTRAP = (905, '7740133212378ffc2433eb6a2f1c519df77b9b8e71aaf61773cd947a7fa11e80')
SOURCE_NAME = 'wasi_ase_cu_emt.py'
LOADER_PATH = 'fixtures/site-wasi/site-wasi-runtime.mjs'
PREFIX = 'ase-3.25.0.dist-info'
PATCHES = (
    (67, 'import.patch', '70fdcda58d9b0e6364776ba8c4ef4e66d83a5dc0',
     'd497b7a594f2a7de568414ea6e7a32bdf1ec504c'),
    (68, 'ops.patch', 'cf8583ba5e4dbcfa0ecccdd864ae09059f93c215',
     'e53acaab2afee0e08755fb7eaad051e072429b76'),
)

def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_regular(path, cap):
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= cap, str(path.name)+' size/type')
    with path.open('rb') as stream:
        data = stream.read(cap+1)
    need(len(data) == info.st_size, str(path.name)+' changed')
    return data


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(raw, expected):
    need((len(raw), sha(raw)) == expected, 'fixed bytes/hash mismatch')
    return raw


def git_blob(raw):
    header = f'blob {len(raw)}\0'.encode()
    return hashlib.sha1(header + raw).hexdigest()


def patch_loader(base, patch):
    target = f'diff --git a/{LOADER_PATH} b/{LOADER_PATH}\n'
    blocks = [item for item in re.split(rb'(?=^diff --git )', patch, flags=re.M)
              if item.startswith(target.encode())]
    need(len(blocks) == 1, 'loader patch target')
    patch_lines = blocks[0].splitlines(keepends=True)
    index = re.fullmatch(rb'index ([0-9a-f]+)\.\.([0-9a-f]+) 100644\n', patch_lines[1])
    need(index and git_blob(base).startswith(index[1].decode()), 'loader base blob')
    lines = base.splitlines(keepends=True)
    output = []
    previous = 0
    hunks = [n for n,line in enumerate(patch_lines) if line.startswith(b'@@ ')]
    need(bool(hunks), 'loader patch has no hunks')
    for hunk, end in zip(hunks, hunks[1:]+[len(patch_lines)]):
        match = re.match(rb'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', patch_lines[hunk])
        need(match, 'loader patch coordinates')
        old, nold, new, nnew = [int(x or 1) for x in match.groups()]
        need(previous <= old-1 <= len(lines), 'loader patch order')
        output += lines[previous:old-1]
        first, index_line = len(output), old-1
        need(first == new-1, 'loader patch target offset')
        for row in patch_lines[hunk+1:end]:
            need(row[:1] in (b' ',b'+',b'-'), 'loader patch row')
            if row[:1] in (b' ',b'-'):
                need(index_line < len(lines) and lines[index_line] == row[1:], 'loader patch context')
                index_line += 1
            if row[:1] in (b' ',b'+'):
                output.append(row[1:])
        need(index_line == old-1+nold and len(output) == first+nnew, 'loader patch count')
        previous = index_line
    result = b''.join(output+lines[previous:])
    need(git_blob(result).startswith(index[2].decode()), 'loader target blob')
    return result


def make_loader():
    raw = read_regular(REPO/'recovery/v61/source'/LOADER_PATH, 10_000)
    need(git_blob(raw) == 'c7c5b9a05fbd2e0a825417c1e3d6e9c5e99ac5c5', 'v61 loader blob')
    for ver, name, source, expected in PATCHES:
        patch = read_regular(REPO/f'recovery/v{ver}'/name, 30_000)
        need(git_blob(patch) == source, f'v{ver} patch blob')
        raw = patch_loader(raw, patch)
        need(git_blob(raw) == expected, f'v{ver} output blob')
    need(sha(raw) == 'af4d993590ebcf469b7d9a098287643c9b4f9e11bf5370f2814ff7cc8652c749', 'v68 loader SHA')
    # Only this staged CI module gains a new capability; the published v68
    # loader and the v59 media directory are never modified.
    changes = (
        (b'PreopenDirectory, Directory} from', b'PreopenDirectory, Directory, OpenDirectory, wasi as wasiTypes} from'),
        (b'const allow=', b"import {admitAseSnapshot,bindAseReadOnlyDirectory} from './ase_lxdir_gate.mjs';\nconst allow="),
        (b'dependencyFiles,dependencyBootstrap,artifact}={})=>{',
         b'dependencyFiles,dependencyBootstrap,artifact,aseCiDirectoryBytes}={})=>{'),
        (b'  const out=collect(4000),err=collect(2000);',
         b'  const aseCiTree=aseCiDirectoryBytes===undefined?null:admitAseSnapshot(code,{fuel,workspaceFiles,datasetBytes,projectFiles,dependencyFiles,dependencyBootstrap,artifact,aseCiDirectoryBytes});\n'
         b'  const out=collect(4000),err=collect(2000);'),
        (b"  const env=['PYTHON_COLORS=0'",
         b"  if(aseCiTree)fds.push(bindAseReadOnlyDirectory(new PreopenDirectory('/lx-deps',entries(aseCiTree)),OpenDirectory,wasiTypes));\n"
         b"  const env=['PYTHON_COLORS=0'"),
    )
    for old, new in changes:
        need(raw.count(old) == 1, 'v68 loader integration context')
        raw = raw.replace(old, new, 1)
    return raw


def make_bundle(wheel_path):
    approved = pin(read_regular(wheel_path, WHEEL[0]), WHEEL)
    spec = json.loads(pin(read_regular(HERE/'ase-cu-closure.json', CLOSURE[0]), CLOSURE))
    files = {}
    with ZipFile(io.BytesIO(approved)) as wheel:
        need(len(wheel.namelist()) == len(set(wheel.namelist())), 'duplicate wheel file')
        for name,item in spec['files'].items():
            need(re.fullmatch(r'ase/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.py',name)
                 and all(part not in ('.','..') for part in name.split('/')), 'closure source path')
            files[name] = pin(wheel.read(name),(item['bytes'],item['sha256']))
        for name in ('METADATA', 'WHEEL'):
            p = f'{PREFIX}/{name}'
            files[p] = wheel.read(p)
        for name in ('COPYING','COPYING.LESSER','LICENSE'):
            p = f'{PREFIX}/licenses/{name}'
            files[p+'.txt'] = wheel.read(p)
    need(len(spec['files'])==71 and len(files)==76, 'fixture closure file count')
    rows = [{'path':name,'bytes':len(files[name])} for name in sorted(files)]
    header = json.dumps({'schema':'lx.directory/v1','files':rows},separators=(',',':')).encode('ascii')
    package = pin(b'LXDIR001'+struct.pack('>I',len(header))+header+
                  b''.join(files[row['path']] for row in rows), DIR)
    source = pin(read_regular(HERE/SOURCE_NAME, SOURCE[0]), SOURCE)
    result = io.BytesIO()
    item = ZipInfo(SOURCE_NAME, date_time=(1980,1,1,0,0,0))
    item.create_system = 3
    item.external_attr = 0o100644 << 16
    with ZipFile(result,'w',compression=ZIP_STORED) as project:
        project.writestr(item,source)
    return package,pin(result.getvalue(),PROJECT)


def save(path,data):
    with path.open('xb') as stream:
        stream.write(data)
    path.chmod(0o600)


def prepare(wheel,out):
    bundle,project=make_bundle(wheel)
    pin(read_regular(HERE/'ase_project_bootstrap.py',BOOTSTRAP[0]),BOOTSTRAP)
    loader=make_loader()
    out.mkdir(mode=0o700)
    for name,data in [('ase.lxd',bundle),('project.zip',project),('ase-ci-runtime.mjs',loader)]:
        save(out/name,data)
    print(json.dumps({'fixture':'ase','package_sha256':sha(bundle),'package_bytes':len(bundle),
                      'project_sha256':sha(project),'ci_loader_sha256':sha(loader),
                      'official_v68_loader_git_blob':PATCHES[-1][3],'wasi_executions':0},sort_keys=True))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('official_wheel',type=Path)
    cli.add_argument('new_local_directory',type=Path)
    args=cli.parse_args()
    prepare(args.official_wheel,args.new_local_directory)
