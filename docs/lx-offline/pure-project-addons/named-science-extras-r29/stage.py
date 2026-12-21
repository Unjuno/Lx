#!/usr/bin/env python3
"""Offline material admission for two fixed local LX named-result examples."""
import argparse
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHA = re.compile(r'^[0-9a-f]{64}$')
RELPATH = re.compile(r'^[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*$')
PROJECT_MAX = 256 * 1024
MCP_MAX = 104 * 1024


def check(value, detail):
    if not value:
        raise ValueError(detail)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode('ascii') + data).hexdigest()


def rel(name):
    check(isinstance(name, str) and RELPATH.fullmatch(name), 'invalid fixed path')
    p = Path(name)
    check(all(part not in ('.', '..') for part in p.parts) and p.as_posix() == name, 'noncanonical fixed path')
    return p


def pinned(data, row):
    check(type(row['bytes']) is int and row['bytes'] == len(data) and SHA.fullmatch(row['sha256'])
          and sha(data) == row['sha256'], 'fixed material bytes differ')
    if 'git_blob' in row:
        check(blob(data) == row['git_blob'], 'fixed official Git blob differs')
    return data


def read(root, name, row, cap):
    check(root.is_dir() and root.resolve() == root, 'local material root must be a canonical directory')
    f = root / rel(name)
    check(f.is_file() and f.resolve() == f and 0 < f.stat().st_size <= cap, 'missing or disallowed material: ' + name)
    return pinned(f.read_bytes(), row)


def validate_compact(f, origin):
    check(f is not None, 'the existing compact archive is required; do not substitute installed uncertainties')
    raw = read(f.parent, f.name, origin['compact'], 20 * 1024 * 1024)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for row in origin['compact_leaves'] + [origin['core_metadata']]:
            name = row['name']
            matches = [q for q in z.infolist() if q.filename == name]
            check(len(matches) == 1 and matches[0].file_size == row['bytes'], 'missing fixed runtime member: ' + name)
            pinned(z.read(matches[0]), row)


def project_bytes(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as z:
        for name, body in sorted(files.items()):
            rel(name)
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, body, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return out.getvalue()


def compact_len(n):
    # Reserve more than the actual tested JSON-RPC envelope; conservative only.
    return 512 + 4 * ((n + 2) // 3)


def stage(case, materials, out, compact=None):
    d = json.loads((HERE / 'cases.json').read_bytes())
    check(d['schema'] == 'lx.offline.source-first.named-science-extras/v1' and case in d['cases'], 'unknown fixed case')
    row = d['cases'][case]
    prog = row['entry']
    data = row['input']
    prefix = f'cases/{case}/'
    files = {prog['module'] + '.py': read(HERE, prefix + prog['filename'], prog, 16384)}
    inp = read(HERE, prefix + data['filename'], data, 16384)
    if case == 'msgpack-energy':
        sources = row['upstream']['selected'] + [row['upstream']['standard_apache_2_0_text']]
        check(len(sources) == 6, 'fixed MsgPack closure')
        for item in sources:
            name = item['archive_path']
            check(name not in files, 'repeated fixed material')
            files[name] = read(materials, item['material_path'], item, 65536)
        check(compact is None, 'compact is not a MessagePack staging input')
    else:
        validate_compact(compact, row['upstream'])
    raw = pinned(project_bytes(files), row['project'])
    check(len(files) == row['project']['members'] and len(raw) <= PROJECT_MAX
          and compact_len(len(raw)) <= MCP_MAX and compact_len(len(inp)) <= MCP_MAX, 'existing Project/intake limit')
    check(out.parent.is_dir() and out.parent.resolve() == out.parent and not out.exists(), 'output must be new')
    out.mkdir(mode=0o700)
    with (out / 'project.zip').open('xb') as f:
        f.write(raw)
    with (out / f"input-{data['name']}.bin").open('xb') as f:
        f.write(inp)
    print(json.dumps({'success': True, 'case': case, 'project_bytes': len(raw), 'project_sha256': sha(raw),
                      'input_bytes': len(inp), 'input_sha256': sha(inp), 'guest_runs': 0, 'submitted': False}, sort_keys=True))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('case', choices=['msgpack-energy', 'uncertainties-covariance', 'tensor-chain'])
    p.add_argument('materials', type=lambda x: Path(x).absolute())
    p.add_argument('new_output', type=lambda x: Path(x).absolute())
    p.add_argument('--compact', type=lambda x: Path(x).absolute())
    a = p.parse_args()
    stage(a.case, a.materials, a.new_output, a.compact)


if __name__ == '__main__':
    main()
