"""Prepare the pinned local native host runtime from two reviewed wheel files.

Offline only. Does not install packages, run wheel code, download, deploy,
or create a Site. Use the resulting directory as a trusted PYTHONPATH.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import stat
from zipfile import ZipFile

LOCK=Path(__file__).resolve().parents[1]/"recovery/library-compat/upstream-reactor-lock.json"
PINNED={
 "wasi_python-0.1.7-py3-none-any.whl":("56422778418171b1020d01e822ecba2393e9fcab704e90ecf6ae098469aa74fe",129422965),
 "wasmtime-51.0.0-py3-none-manylinux1_x86_64.whl":("cb4a48bae3de3c0ca99a67e05debbe4bfe48bea7f25ac71ee42fb3fd681ef93c",9533374),
}
MAX_TOTAL=384*1024*1024
MAX_MEMBER=128*1024*1024
SAFE=re.compile(r"[A-Za-z0-9_.+-]+(?:/[A-Za-z0-9_.+-]+)*")

def prepare(wheel_dir,output):
    wheel_dir,output=Path(wheel_dir),Path(output)
    rows=json.loads(LOCK.read_text())
    if {r["filename"]:(r["sha256"],r["bytes"]) for r in rows}!=PINNED or len(rows)!=2:
        raise ValueError("unexpected native runtime wheel lock")
    # Never use a preexisting destination or execute any wheel payload.
    if output.exists():raise FileExistsError(output)
    archives=[];seen=set();dirs=set();total=0;count=0
    try:
        for r in rows:
            f=(wheel_dir/r["filename"]).open("rb")
            try:
                if f.seek(0,2)!=r["bytes"]:raise ValueError("wheel size mismatch")
                f.seek(0)
                if hashlib.file_digest(f,"sha256").hexdigest()!=r["sha256"]:raise ValueError("wheel SHA-256 mismatch")
                f.seek(0);z=ZipFile(f)
                archives.append((f,z))
            except BaseException:
                f.close();raise
            for i in z.infolist():
                path=i.orig_filename.rstrip("/")
                typ=stat.S_IFMT(i.external_attr>>16)
                if not SAFE.fullmatch(path) or any(p in (".","..") for p in path.split("/")) or typ not in (0,stat.S_IFREG,stat.S_IFDIR) or i.flag_bits&1:
                    raise ValueError("unsupported wheel member")
                if i.is_dir():
                    if typ not in (0,stat.S_IFDIR) or path in seen:raise ValueError("wheel directory collision")
                    dirs.add(path);continue
                if typ==stat.S_IFDIR or path in seen or path in dirs or i.file_size>MAX_MEMBER:
                    raise ValueError("wheel file collision or size")
                for parent in Path(path).parents:
                    if str(parent)=="." :continue
                    if parent.as_posix() in seen:raise ValueError("wheel path collision")
                    dirs.add(parent.as_posix())
                seen.add(path);count+=1;total+=i.file_size
                if count>4096 or total>MAX_TOTAL:raise ValueError("wheel expanded capacity")
        if "native-preparation.json" in seen or "native-preparation.json" in dirs:
            raise ValueError("reserved manifest name")
        output.mkdir()
        try:
            for f,z in archives:
                for i in z.infolist():
                    if i.is_dir():continue
                    dest=output/i.orig_filename
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    with z.open(i) as src,dest.open("xb") as dst:
                        # The hashes and bounded member lengths have been checked.
                        shutil.copyfileobj(src,dst,1024*1024)
                    if dest.stat().st_size!=i.file_size:raise ValueError("wheel member length mismatch")
            record={"schema":"lx.native.preparation/v1","files":count,"expanded_bytes":total,"wheels":rows,
                    "platform":"linux-x86_64","runtime_execution":False}
            (output/"native-preparation.json").write_text(json.dumps(record,indent=2,sort_keys=True)+"\n")
            return record
        except BaseException:
            shutil.rmtree(output)
            raise
    finally:
        for f,z in archives:z.close();f.close()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wheel-dir",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();print(json.dumps(prepare(a.wheel_dir,a.output),indent=2))
