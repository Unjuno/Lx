"""Prepare only the original fixed r2 Dask project and dependency bytes.

Run offline with the nine already obtained official pinned wheels. This tool
does not retrieve wheels, install/import a package, launch WASI, or contact Sites.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED


HERE = Path(__file__).resolve().parent
LEGACY = HERE.parents[1] / 'legacy-dask-sync'
INPUTS = {
    'public-wheel-pins.json': (4096, '184f895cdd0b08aea7b03535076b7e3d2af0d5bbf4eb00a0a507f10ebfc61b4e'),
    'package-manifest.json': (4096, 'd67ae66fd500cee757e8e9167cfbec8804400ce742d769684c8183195fa93829'),
    'make_candidate_r2.py': (8192, '2b80d32b75749eb135a2265ac59d9930f2905a9750206caed0f89b090b4e4def'),
    'lx_original_dask_sync.py': (2048, '761e91f5a77d2c743abfc2c4d718fdfaa1f43848e2fd5986e5983a9e08ef51f1'),
}
GROUPS = {
    'project': (769, 1, '71d785bbcb83d698a56b9b8e7fb2853d704af8e25df454c57b54a37950688d55'),
    'directory_dependency': (1_953_254, 145, '65caef52738e6bae38406b6b68e7629d84ba5cb97ffbe8f6d9ed82fa1c42e1a0'),
    'small_dependency_a': (256_838, 84, 'a642b4cc79b7265014555c963ad11a404378dac32a274db0e1c134c18fff71d0'),
    'small_dependency_b': (256_168, 45, 'bb419ca856b196202df94e4f6a8f6596150aaf5b012eeec4a8f710de18e60b73'),
}
ZIP_EXPANDED = {'small_dependency_a': 925_208, 'small_dependency_b': 966_316}
ROOTS = {
    'directory_dependency': (('dask','toolz','tlz','yaml'), ('dask','toolz','pyyaml')),
    'small_dependency_a': (('fsspec','partd','locket','cloudpickle'), ('fsspec','partd','locket','cloudpickle')),
    'small_dependency_b': (('click','packaging'), ('click','packaging')),
}
SUFFIX = ('.py','.txt','.json','.csv','.npy','.npz','.rst','.md','.toml','.yaml','.yml',
          '.ini','.cfg','.xml','.html','.css','.svg','.png','.jpg','.jpeg','.pyi','.typed','.dat','.tsv')


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_pinned(path, cap, digest, exact=None):
    when = path.lstat()
    check(stat.S_ISREG(when.st_mode) and 0 < when.st_size <= cap, 'wrong file kind or size: '+path.name)
    with path.open('rb') as f:
        body = f.read(cap+1)
    check(len(body)==when.st_size and (exact is None or len(body)==exact) and
          hashlib.sha256(body).hexdigest()==digest, 'fixed bytes differ: '+path.name)
    return body


def allowed(name, group):
    check(type(name) is str and len(name)<=240 and
          re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*',name), 'member path')
    parts=name.split('/')
    check(not any(x in ('.','..') for x in parts), 'non-canonical member path')
    if group=='project':
        return name=='lx_original_dask_sync.py'
    root,meta=ROOTS[group]
    if parts[0] in root:
        return len(parts)>1 and name.endswith(SUFFIX)
    return (len(parts)==2 and parts[1] in ('METADATA','WHEEL') and
            any(re.fullmatch(re.escape(dist)+r'-[A-Za-z0-9_.-]+\.dist-info',parts[0],re.I) for dist in meta))


def zip_inventory(body, group, members):
    check(len(body)<=256*1024 and members<=128, 'ZIP budget')
    with ZipFile(io.BytesIO(body)) as z:
        rows=z.infolist()
        check(len(rows)==members and len({i.filename for i in rows})==members, 'ZIP members')
        total=0
        for row in rows:
            check(row.orig_filename==row.filename and allowed(row.filename,group)
                  and not row.is_dir() and stat.S_IFMT(row.external_attr>>16)==stat.S_IFREG
                  and not row.flag_bits&1 and row.compress_type in (ZIP_STORED,ZIP_DEFLATED)
                  and 0<=row.file_size<=1024*1024, 'non-profile ZIP member')
            total+=row.file_size
        check(total<=2*1024**2 and total==ZIP_EXPANDED.get(group,total), 'ZIP expanded bytes')
        check(z.testzip() is None, 'ZIP CRC')
        return total


def directory_inventory(body, members):
    group='directory_dependency'
    check(12<len(body)<=2*1024**2 and body[:8]==b'LXDIR001' and members<=256, 'directory budget/magic')
    head=struct.unpack('>I',body[8:12])[0]
    check(0<head<=64*1024 and 12+head<len(body), 'directory header budget')
    raw=body[12:12+head]
    h=json.loads(raw)
    check(list(h)==['schema','files'] and h['schema']=='lx.directory/v1' and
          type(h['files']) is list and len(h['files'])==members and
          json.dumps(h,separators=(',',':')).encode('ascii')==raw, 'directory header')
    last=''
    total=0
    installed=set()
    for e in h['files']:
        check(type(e) is dict and list(e)==['path','bytes'], 'directory member schema')
        p,n=e['path'],e['bytes']
        check(allowed(p,group) and last<p and type(n) is int and 0<=n<=1024*1024, 'directory member')
        last=p; total+=n; installed.add(p)
    check(total==len(body)-12-head and 'dask/dask.yaml' in installed, 'directory resources or bounds')
    return total


def save(path, raw):
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as f:
        f.write(raw)


def prepare(wheels, out):
    check(wheels.is_dir() and not wheels.is_symlink(), 'wheel directory must already exist')
    check(not os.path.lexists(out), 'output must not already exist')
    data={n:read_pinned(LEGACY/n,*row) for n,row in INPUTS.items()}
    lock=json.loads(data['public-wheel-pins.json'])
    check(len(lock)==9 and sum(r['bytes'] for r in lock)==2_917_916 and
          len({r['filename'] for r in lock})==9, 'fixed official wheel set')
    expected=json.loads(data['package-manifest.json'])
    check(expected['artifacts']=={n:{'bytes':s,'paths':count,'sha256':digest}
                                  for n,(s,count,digest) in GROUPS.items()}, 'fixed artifact manifest')
    with tempfile.TemporaryDirectory(prefix='lx-dask-fixed-') as temp:
        work=Path(temp)
        for name in ('make_candidate_r2.py','public-wheel-pins.json','lx_original_dask_sync.py'):
            save(work/name,data[name])
        for row in lock:
            name=row['filename']
            check(re.fullmatch(r'[A-Za-z0-9_.-]+\.whl',name), 'fixed wheel filename')
            body=read_pinned(wheels/name,row['bytes'],row['sha256'],exact=row['bytes'])
            save(work/name,body)
        p=subprocess.run([sys.executable,'-SIB',str(work/'make_candidate_r2.py')],cwd=work,
                         capture_output=True,timeout=30)
        check(p.returncode==0,'published packer failed (no payload admitted): '+p.stderr.decode('utf-8','replace')[-700:])
        prepared=work/'prepared-r2'
        raw_manifest=read_pinned(prepared/'manifest.json',*INPUTS['package-manifest.json'])
        check(raw_manifest==data['package-manifest.json'],'regenerated manifest bytes differ')
        material={}
        facts={}
        for name,(size,count,digest) in GROUPS.items():
            body=read_pinned(prepared/(name+'.bin'),size,digest,exact=size)
            expanded=(directory_inventory(body,count) if name=='directory_dependency'
                      else zip_inventory(body,name,count))
            material[name]=body
            facts[name]={'bytes':size,'paths':count,'expanded_bytes':expanded,'sha256':digest}
        with ZipFile(io.BytesIO(material['project'])) as project:
            check(project.read('lx_original_dask_sync.py')==data['lx_original_dask_sync.py'],'project source differs')
        out.mkdir(mode=0o700)
        for name,body in material.items():
            save(out/(name+'.bin'),body)
        report={'schema':'lx.dask-fixed-preparation/v1','published_wheels_verified':9,
                'published_wheel_bytes':2_917_916,'artifacts':facts,'fresh_wasi_guests':0,'sites_calls':0}
        print(json.dumps(report,sort_keys=True))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('wheel_directory',type=Path)
    p.add_argument('new_directory',type=Path)
    args=p.parse_args()
    try:
        prepare(args.wheel_directory,args.new_directory)
    except (OSError,ValueError,subprocess.SubprocessError) as e:
        p.exit(2,'Dask fixed preparation refused: '+str(e)+'\n')


if __name__=='__main__':
    main()
