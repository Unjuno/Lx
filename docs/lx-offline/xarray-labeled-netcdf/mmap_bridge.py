"""Repair the known pandas mmap import barrier without providing a fake mmap module."""
from hashlib import sha256
from io import BytesIO
import argparse
import ast
import _imp
from pathlib import Path
import json
import tarfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

PANDAS="ecb9b2d8a817b1e1ba1fdb90c0abe9eab31b4fdf2562b7a56b86ac66ace17e49"
BASE="c8c7b0e0a134134044a02ae3f211f2e65535d795650b73eaa26bcb80544e5b17"
MODULES=("pandas/io/common.py","pandas/io/parsers/readers.py","pandas/io/excel/_openpyxl.py")
GUARD="""try:
    import mmap
except ModuleNotFoundError as exc:
    if exc.name != "mmap":
        raise
    mmap = None
"""
# This package candidate preserves availability when mmap exists, otherwise
# removes it from type checks and explicitly refuses paths that need it.


def need(ok,label):
    if not ok:
        raise ValueError(label)


def expect_replace(source,old,new):
    need(source.count(old)==1, "unexpected source marker")
    return source.replace(old,new)


def original_sources(tarball,patch):
    blob=tarball.read_bytes()
    need(sha256(blob).hexdigest()==PANDAS,"pandas source distribution")
    with tarfile.open(fileobj=BytesIO(blob),mode="r:gz") as t:
        raw={n:t.extractfile("pandas-3.1.0/"+n).read().decode() for n in MODULES}
    patch_bytes=patch.read_bytes()
    need(sha256(patch_bytes).hexdigest()=="ed8fa95f05ad0d0ed83fb9be90b2241f2e0a98635a180e33fc4980c36f780a55","donor zstd patch")
    change=patch_bytes.decode().splitlines(keepends=True)
    begin=next(i for i,line in enumerate(change) if line.startswith("@@ "))+1
    hunk=change[begin:]
    need(all(line.startswith((" ","+","-")) for line in hunk),"donor patch structure")
    old="".join(line[1:] for line in hunk if line.startswith((" ","-")))
    replaced="".join(line[1:] for line in hunk if line.startswith((" ","+")))
    raw[MODULES[0]]=expect_replace(raw[MODULES[0]],old,replaced)
    return raw


def bounded(sources):
    changed={n:expect_replace(text,"import mmap\n",GUARD) for n,text in sources.items()}
    t=changed[MODULES[0]]
    t=expect_replace(t,"(str, bytes, mmap.mmap)", 
                     "(str, bytes) + ((mmap.mmap,) if mmap is not None else ())")
    t=expect_replace(t,"return isinstance(handle, (mmap.mmap, IOBase))",
                     "return isinstance(handle, (IOBase,) + ((mmap.mmap,) if mmap is not None else ()))")
    t=expect_replace(t,'    """Try to memory map file/buffer."""\n',
                     '    """Try to memory map file/buffer."""\n'
                     '    if memory_map and mmap is None:\n'
                     '        raise NotImplementedError("memory_map=True requires mmap")\n')
    changed[MODULES[0]]=t
    t=changed[MODULES[1]]
    t=expect_replace(t,"    # mmap the file once and pass zero-copy memoryview slices to each thread",
                     '    if mmap is None:\n'
                     '        raise NotImplementedError("parallel CSV requires mmap")\n'
                     '    # mmap the file once and pass zero-copy memoryview slices to each thread')
    changed[MODULES[1]]=t
    t=changed[MODULES[2]]
    t=expect_replace(t,'        if "r+" in self._mode and not isinstance(self._handles.handle, mmap.mmap):',
                     '        if "r+" in self._mode and (mmap is None or not isinstance(self._handles.handle, mmap.mmap)):')
    changed[MODULES[2]]=t
    for n,s in changed.items():
        ast.parse(s,n)
    return changed


def assemble(base,tarball,donor_patch,output):
    b=base.read_bytes()
    need(sha256(b).hexdigest()==BASE,"original admitted ZIP")
    original=original_sources(tarball,donor_patch)
    after=bounded(original)
    patched={}
    with ZipFile(BytesIO(b)) as src:
        contents={n:src.read(n) for n in src.namelist()}
        need(len(contents)==len(src.namelist())==4368,"original member count")
        for name,source in original.items():
            key=name+"c"
            data=contents.pop(key)
            h=int.from_bytes(data[:4],"little")
            need(data[:4]==bytes.fromhex("520e0d0a") and data[4:8]==b"\x01\0\0\0"
                 and _imp.source_hash(h,source.encode())==data[8:16],"exact donor source "+name)
            need(name not in contents,"existing source")
            contents[name]=after[name].encode()
            patched[name]={"from_pyc_sha256":sha256(data).hexdigest(),
                           "original_source_sha256":sha256(source.encode()).hexdigest(),
                           "updated_source_sha256":sha256(contents[name]).hexdigest()}
    with ZipFile(output,"x") as out:
        for name,body in sorted(contents.items()):
            info=ZipInfo(name,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100444<<16
            out.writestr(info,body,compress_type=ZIP_DEFLATED,compresslevel=9)
    result=output.read_bytes()
    need(len(result)<=32<<20,"ZIP cap")
    return dict(bytes=len(result),sha256=sha256(result).hexdigest(),from_base=BASE,modified=patched,
                preserved=len(contents)-len(patched),fake_modules=0)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ("base","tarball","donor_patch","output"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    print(json.dumps(assemble(a.base,a.tarball,a.donor_patch,a.output),sort_keys=True,indent=2))
