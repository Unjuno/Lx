"""Opt-in source overlay for a restored L1 v68 candidate; never deploys."""
import argparse
from pathlib import Path

OLD = '            if not i.is_dir() and not clean.endswith((".py", ".txt", ".json", ".csv", ".npy", ".npz", ".safetensors")):'
NEW = '''            resource = clean.endswith((".py", ".txt", ".json", ".csv", ".npy", ".npz", ".safetensors", ".lark", ".rst", ".md", ".toml", ".yaml", ".yml", ".ini", ".cfg", ".xml", ".html", ".css", ".svg", ".png", ".jpg", ".jpeg", ".pyi", ".typed"))
            metadata = re.fullmatch(r"[A-Za-z0-9_.-]+[.]dist-info/(?:METADATA|WHEEL)", clean)
            if not i.is_dir() and not (resource or metadata):'''
CAP = "  inline_dependencies:{tool:'runner_submit_site_wasi',input:'inputs.dependency_ids',runtime:'pure_python_zipimport',count:3,zip_bytes_each:262144,expanded_bytes_each:2097152,native_extensions:false},"
CAP_NEW = CAP + "\n  bundle_resource_profile:'resources',"


def apply(root, check=False):
    root = Path(root)
    replacements = [(root / 'project-bundle.mjs', OLD, NEW), (root / 'runner-diagnostics.mjs', CAP, CAP_NEW)]
    changes = []
    for path, old, new in replacements:
        src = path.read_text(encoding='utf-8')
        if src.count(old) != 1 or new in src:
            raise ValueError(f'unexpected source or already applied: {path.name}')
        changes.append((path, src.replace(old, new, 1)))
    if not check:
        for path, src in changes:
            path.write_text(src, encoding='utf-8')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('restored_directory', type=Path)
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    apply(a.restored_directory, a.check)
    print('source check passed' if a.check else 'candidate source patched; build and acceptance pending')
