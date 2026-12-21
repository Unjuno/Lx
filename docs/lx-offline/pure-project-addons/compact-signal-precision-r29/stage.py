#!/usr/bin/env python3
"""Deterministically stage one fixed, compact-runtime LX Project without running it."""
import argparse
import hashlib
import io
import json
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def verify(raw, pin, name):
    if len(raw) != pin['bytes'] or hashlib.sha256(raw).hexdigest() != pin['sha256']:
        raise ValueError(f'{name} does not match the fixed byte pin')
    return raw


def safe_file(p, pin, cap):
    if p.resolve() != p or not p.is_file() or p.stat().st_size > cap:
        raise ValueError(f'{p.name}: exact regular file required')
    return verify(p.read_bytes(), pin, p.name)


def stage(case, archive, output):
    lock = json.loads((HERE / 'cases.json').read_bytes())
    row = lock['cases'][case]
    compact = safe_file(archive, lock['compact'], 20 * 1024 * 1024)
    with zipfile.ZipFile(io.BytesIO(compact)) as z:
        seen = set()
        for item in row['runtime_members']:
            name = item['path']
            matches = [m for m in z.infolist() if m.filename == name]
            if name in seen or len(matches) != 1 or matches[0].file_size != item['bytes']:
                raise ValueError(f'{name}: missing, duplicate, or changed fixed member')
            verify(z.read(matches[0]), item, name)
            seen.add(name)
    root = HERE / 'cases' / case
    entry = row['entry']
    inp = row['input']
    file = entry['module'] + '.py'
    body = safe_file(root / file, entry, 16384)
    fixture = safe_file(root / inp['filename'], inp, 16384)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        info = zipfile.ZipInfo(file, (1980, 1, 1, 0, 0, 0))
        info.create_system = 3
        info.external_attr = 0o100644 << 16
        z.writestr(info, body, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    project = verify(buf.getvalue(), row['project'], 'Project')
    def bound(n):
        return 512 + 4 * ((n + 2) // 3)
    if len(project) > 256 * 1024 or any(bound(n) > 104 * 1024 for n in (len(project), len(fixture))):
        raise ValueError('fixed Project exceeds existing intake limits')
    if output.parent.resolve() != output.parent or output.exists():
        raise ValueError('new output directory required')
    output.mkdir(mode=0o700)
    (output / 'project.zip').write_bytes(project)
    (output / f"input-{inp['name']}.bin").write_bytes(fixture)
    print(json.dumps({'case': case, 'project_bytes': len(project), 'project_sha256': row['project']['sha256'],
                      'input_bytes': len(fixture), 'input_sha256': inp['sha256'], 'guest_runs': 0, 'submitted': False}, sort_keys=True))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('case', choices=('rolling-mad', 'dilog-points', 'min-cost-flow'))
    p.add_argument('compact', type=lambda a: Path(a).absolute())
    p.add_argument('new_output', type=lambda a: Path(a).absolute())
    a = p.parse_args()
    stage(a.case, a.compact, a.new_output)


if __name__ == '__main__':
    main()
