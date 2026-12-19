"""Read-only admission and arithmetic audit of the fixed published Dask r2 profile."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PINS = {
    'package-manifest.json': 'd67ae66fd500cee757e8e9167cfbec8804400ce742d769684c8183195fa93829',
    'dask-r2-a.started.json': '63eced8c81b73027169d903de4bb9169cc161572dee660926313c48578216f99',
    'dask-r2-a.terminal.json': '25344e16fbbfc37951a5d5a21c1833907730cd803596b4f82a0188f889d40b50',
    'project-bundle.mjs': '27c9bfbfe22248f5bac368a853e7924ed98b7d816acc68bb7e3100df19dfa51e',
    'site-wasi-runtime.mjs': '4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5',
}
REQUIRED = ('project', 'directory_dependency', 'small_dependency_a', 'small_dependency_b')
STDOUT_SHA = '21ffb31898eccc4c9c2ea8e3dea54303e2e036de357a01b19f9fd59fe762020b'


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(b):
    return sha256(b).hexdigest()


def pinned(p, expected, cap):
    require(p.is_file() and not p.is_symlink() and p.stat().st_size <= cap, 'missing/invalid ' + p.name)
    with p.open('rb') as f:
        b = f.read(cap + 1)
    require(len(b) <= cap and sha(b) == expected, 'fixed input changed: ' + p.name)
    return b


def read_json(n):
    return json.loads(pinned(HERE/n, PINS[n], 16_384))


def existing_evidence():
    start, terminal = (read_json(n) for n in ('dask-r2-a.started.json', 'dask-r2-a.terminal.json'))
    require(terminal['state'] == 'succeeded' and terminal['exit_code'] == 0 and terminal['stop_observed'] is True,
            'not a stopped success')
    require(terminal['stdout_truncated'] is False and terminal['stderr_truncated'] is False
            and terminal['stderr'] == '' and terminal['termination'] is None, 'incomplete terminal')
    require(terminal['start_sha256'] == PINS['dask-r2-a.started.json']
            and terminal['pins'] == start['pins'], 'producer identity mismatch')
    receipt, manifest = terminal['receipt'], terminal['execution_manifest']
    for key in ('job_id', 'attempt_id', 'request_id'):
        require(terminal[key] == receipt[key], 'saved result identity differs: ' + key)
    require(receipt['request_fingerprint'] == manifest['request_fingerprint']
            and start['request_id'] == terminal['request_id'] and receipt['dispatch'] == 'not_requested',
            'not the original read-only receipt')
    require(all(terminal[k] == 1 for k in ('real_wasi_guests', 'callbacks', 'claims', 'terminals', 'archives'))
            and terminal['readonly_writes'] == 0 and terminal['same_after_simulated_expiry'] is True,
            'wrong saved attempt/retrieval scope')
    raw = terminal['stdout'].encode('utf-8')
    require(sha(raw) == terminal['stdout_sha256'] == STDOUT_SHA, 'stdout fingerprint mismatch')
    n, width = 100_000, 8192
    expected = {'case':'dask', 'records':n, 'chunks':len(range(0,n,width)), 'sum':sum(range(n)),
                'dask':'2025.5.1', 'numpy':'2.5.4', 'platform':'wasi'}
    out = json.loads(raw)
    require(out == expected and all(type(out[k]) is int for k in ('records','chunks','sum')), 'independent integer oracle')
    return {'source':'published capture; no new run or archive read', 'stdout_sha256':sha(raw),
            'result':out, 'prior_recovery_storage':'mock bucket after simulated expiry'}


def layout(manifest, prepared):
    require(set(manifest) == set(REQUIRED), 'incomplete layout')
    count = sum(manifest[n]['paths'] for n in REQUIRED)
    if prepared:
        for n in REQUIRED:
            row = manifest[n]
            p = prepared/(n+'.bin')
            b = pinned(p,row['sha256'],row['bytes'])
            require(len(b)==row['bytes'],'layout byte count changed')
            if n == 'directory_dependency':
                require(b[:8] == b'LXDIR001', 'directory signature')
                end = 12+struct.unpack('>I',b[8:12])[0]
                files = json.loads(b[12:end])['files']
                require(len(files)==row['paths'] and 'dask/dask.yaml' in {f['path'] for f in files}
                        and end+sum(f['bytes'] for f in files)==len(b), 'directory inventory')
            else:
                with ZipFile(p) as z:
                    require(len(z.infolist())==row['paths'] and z.testzip() is None, 'archive inventory')
    return count


def audit(project, loader, prepared):
    code = pinned(project,PINS['project-bundle.mjs'],32_768).decode('utf-8')
    wasi = pinned(loader,PINS['site-wasi-runtime.mjs'],32_768).decode('utf-8')
    # Do not silently inherit new limits or read an unverified loader.
    for token in ('const l1BundleLimit=256*1024', 'len(items) > 128', '_validate("/work/dependencies.zip")'):
        require(token in code, 'bundle contract moved')
    require('projectFiles.length>2' in wasi and 'directoryFiles' not in wasi and 'dependencyFiles' not in wasi,
            'mount contract moved')
    suffix_line = next(x for x in code.splitlines() if 'bundle_file_type' in x)
    require('.yaml' not in suffix_line and '.yml' not in suffix_line,'resource contract moved')
    if prepared:
        require(prepared.is_dir() and not prepared.is_symlink(), 'prepared material must be a directory')
    counts = read_json('package-manifest.json')['artifacts']
    count = layout(counts, prepared)
    require(count==275 and count>256, 'closure accounting changed')
    evidence = existing_evidence()
    return {
        'schema':'lx.dask-v59-admission/v1', 'admitted':False, 'fresh_guests':0, 'sites_calls':0,
        'scope':'pinned public v59 normal Project versus the unmodified saved r2 profile',
        'layout_paths':count, 'max_project_and_dependency_paths':256,
        'max_bytes_per_zip':262_144, 'max_dependency_zips':1,
        'local_artifacts': 'four payloads independently pinned' if prepared else 'manifest only',
        'evidence':evidence,
        'constraints':['ordinary v59 has no directory dependency',
                       'preserving the recorded profile exceeds two ZIP member budgets by 19',
                       'upstream config opens dask.yaml; published ZIP validator disallows YAML'],
        'versions':{'dask':'2025.5.1', 'old_linux_numpy':'2.2.6', 'public_v59_and_prior_local_numpy':'2.5.4'},
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project-bundle',type=Path,default=ROOT/'project-bundle.mjs')
    p.add_argument('--loader',type=Path,default=ROOT/'recovery/v43/source/fixtures/site-wasi/site-wasi-runtime.mjs')
    p.add_argument('--prepared',type=Path,help='optional already-rebuilt exact published payload directory')
    p.add_argument('--require-admitted',action='store_true',help='exit 2 for the verified admission refusal')
    a=p.parse_args()
    report=audit(a.project_bundle,a.loader,a.prepared)
    print(json.dumps(report,sort_keys=True))
    return 2 if a.require_admitted and not report['admitted'] else 0


if __name__=='__main__':
    raise SystemExit(main())
