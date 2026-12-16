import argparse,hashlib,json
from pathlib import Path
from base64 import b64encode
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

def pack(out):
    members={"job.py":Path("job.py").read_bytes(),"source.txt":b64encode(Path("input.bin").read_bytes()),"stream_fortran.py":Path("stream_fortran.py").read_bytes(),"scipy-license.txt":Path("scipy-license.txt").read_bytes()}
    if not 0<len(members["job.py"])<=16384 or not 0<len(members["source.txt"])<=10924:
        raise ValueError("project size")
    with ZipFile(out,"x") as z:
        for name,data in sorted(members.items()):
            info=ZipInfo(name,(2020,1,1,0,0,0)); info.create_system=3; info.external_attr=0o100444<<16
            z.writestr(info,data,ZIP_DEFLATED,compresslevel=9)
    sha=lambda b:hashlib.sha256(b).hexdigest()
    return dict(sha256=sha(out.read_bytes()),bytes=out.stat().st_size,members={n:sha(b) for n,b in members.items()})

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    print(json.dumps(pack(parser.parse_args().out),sort_keys=True,indent=2))
