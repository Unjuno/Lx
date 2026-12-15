#!/usr/bin/env python3
"""Hash preflight for the archived LX v59 and isolated metered KMeans pair."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat

ZIP_BYTES=33388683
ZIP_SHA="7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3"
WASM_BYTES=57189096
WASM_SHA="0dbcff23143643751e658dc87a10aa9f998667e7c7644a226de20903072a0819"
RUNNER={
    "site-wasi-runtime.mjs":"a457750026b2f1e8cad2ab8f707895e7ea2d267415ec9066a1b9dea940a1bb83",
    "shim/package.json":"4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c",
    "shim/dist/debug.js":"a91848ee180529e2a60c05dfb9584cad19cd4e1c6f391fdb76a938bcae4c0328",
    "shim/dist/fd.js":"9e82e1fc1bfd3e3573f64349dc42b4b624ed61d24e5c553f2bb4d041444f166c",
    "shim/dist/fs_mem.js":"85dbc9e0ee784d9ff8b55452644e00bf7058e32355aab974f8b71d7d85772324",
    "shim/dist/fs_opfs.js":"4b96aaeb5ac5986cf802cbf22b975c656682d22a38248160c96fc2ded5644869",
    "shim/dist/index.js":"7e2fd52ee3f728bb0b1d6e449724e0f13e3d586bb25bde6e02a66366175b5605",
    "shim/dist/strace.js":"ece435d3784d928d02bff4d015b7cb686f8c06de8536ff9f8ebc38a8f403a3be",
    "shim/dist/wasi.js":"168eb977a826f75ab0c39f9322f78cc58dbd5b233019ad1d6a7e940af8a7c4aa",
    "shim/dist/wasi_defs.js":"0db0f42ba330749a7b05095ea1fd0ff63fd2b30e84cead30fe4c28359d15f194",
}

def verify_file(path,label,expected,exact_bytes=None,maximum=256*1024):
    # Read one regular file handle and check it did not change during the hash.
    flags=os.O_RDONLY | getattr(os,"O_NONBLOCK",0)
    fd=os.open(path,flags)
    with os.fdopen(fd,"rb") as f:
        before=os.fstat(f.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"{label} is not a regular file")
        if exact_bytes is not None:
            if before.st_size!=exact_bytes:
                raise ValueError(f"{label} length mismatch: got {before.st_size}, require {exact_bytes}")
        elif not 0<before.st_size<=maximum:
            raise ValueError(f"{label} size outside verified bound")
        hasher=hashlib.sha256()
        remaining=before.st_size
        while remaining:
            block=f.read(min(remaining,1<<20))
            if not block:
                raise ValueError(f"{label} read was truncated")
            hasher.update(block)
            remaining-=len(block)
        if f.read(1):
            raise ValueError(f"{label} grew during read")
        after=os.fstat(f.fileno())
        if (before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_size,after.st_mtime_ns,after.st_ctime_ns):
            raise ValueError(f"{label} changed during read")
        observed=hasher.hexdigest()
        if observed!=expected:
            raise ValueError(f"{label} SHA-256 mismatch: got {observed}, require {expected}")
    return {"bytes":before.st_size,"sha256":observed}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-zip",required=True,type=Path)
    parser.add_argument("--wasm",required=True,type=Path)
    parser.add_argument("--runner-dir",required=True,type=Path)
    a=parser.parse_args()
    checked={}
    errors=[]
    for key,spec in {
        "python_zip":(a.python_zip,"Python ZIP",ZIP_SHA,ZIP_BYTES),
        "metered_wasm":(a.wasm,"metered Wasm",WASM_SHA,WASM_BYTES),
        **{path:(a.runner_dir/path,"runner "+path,h,None) for path,h in RUNNER.items()},
    }.items():
        try:
            checked[key]=verify_file(*spec)
        except (OSError,ValueError) as exc:
            errors.append(str(exc))
    if errors:
        parser.exit(2,"\n".join(errors)+"\n")
    print(json.dumps({"scope":"artifact identity only, not estimator fit",
                      "python_zip":checked["python_zip"],
                      "metered_wasm":checked["metered_wasm"],"runner_files_verified":len(RUNNER),
                      "guest_starts":0,"wasm_compiled":False},sort_keys=True,indent=2))

if __name__=="__main__":
    main()
