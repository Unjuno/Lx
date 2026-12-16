"""Check donor xarray .pyc provenance against the actual upstream Git source tag."""
import _imp
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
from zipfile import ZipFile

COMMIT="2f3339b20e6ea0e856a0b89a2c75b00ad275f080"
PIN="c8c7b0e0a134134044a02ae3f211f2e65535d795650b73eaa26bcb80544e5b17"


def main():
    checkout, archive=map(Path,sys.argv[1:])
    if subprocess.check_output(["git","-C",str(checkout),"rev-parse","HEAD"],text=True).strip()!=COMMIT:
        raise ValueError("upstream commit")
    if not archive.is_file() or archive.stat().st_size>32<<20 or sha256(archive.read_bytes()).hexdigest()!=PIN:
        raise ValueError("WASI ZIP")
    with ZipFile(archive) as z:
        members=sorted(n for n in z.namelist() if n.startswith("xarray/") and n.endswith(".pyc"))
        if len(members)!=123:
            raise ValueError("xarray inventory")
        for p in members:
            # Read the committed bytes, not a potentially edited working-tree file.
            src=subprocess.check_output(["git","-C",str(checkout),"show",f"{COMMIT}:{p[:-1]}"])
            code=z.read(p)
            if (code[:4]!=bytes.fromhex("520e0d0a") or int.from_bytes(code[4:8],"little")!=1
                    or _imp.source_hash(int.from_bytes(code[:4],"little"),src)!=code[8:16]):
                raise ValueError("PEP 552 source hash mismatch: "+p)
    print(json.dumps(dict(xarray_commit=COMMIT,hash_based_bytecode_members=len(members),
                          matching_source_hashes=len(members)),sort_keys=True))


if __name__=="__main__":
    main()
