"""Prepare a deliberately incomplete test archive from the pristine logic ZIP."""
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
import hashlib
import json

EXPECTED_GOOD = "a4bafb01d145a3b2dd2e39c5af9d81003e1b9b8ebd8ce4a1739d1c24bcda2a0f"
SOURCE, OUTPUT = map(Path, sys.argv[1:])
sha = lambda raw: hashlib.sha256(raw).hexdigest()
assert sha(SOURCE.read_bytes()) == EXPECTED_GOOD
removed = "typing_extensions.py"
with ZipFile(SOURCE) as original, ZipFile(OUTPUT, "x", allowZip64=False) as edited:
    names = original.namelist()
    assert len(names) == len(set(names)) == 62 and names.count(removed) == 1
    for old in original.infolist():
        if old.filename == removed:
            continue
        info = ZipInfo(old.filename, old.date_time)
        info.create_system = old.create_system
        info.external_attr = old.external_attr
        edited.writestr(info, original.read(old), compress_type=ZIP_DEFLATED, compresslevel=9)
with ZipFile(SOURCE) as original, ZipFile(OUTPUT) as edited:
    expected = sorted(set(original.namelist()) - {removed})
    assert edited.testzip() is None and sorted(edited.namelist()) == expected
    assert all(original.read(name) == edited.read(name) for name in expected)
print(json.dumps({"bytes":OUTPUT.stat().st_size,"sha256":sha(OUTPUT.read_bytes()),"removed":[removed],
                  "members_unchanged":len(expected)},sort_keys=True))
