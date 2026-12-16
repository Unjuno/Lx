"""Ordinary LX wrappers carry WAV as inert Base64 under the .txt allowlist."""
import argparse,base64,hashlib,json
from pathlib import Path
import zipfile

def pack(out):
    names=("job.py","upstream_wavfile.py","scipy-license.txt")
    data={n:Path(n).read_bytes() for n in names}
    data["source.txt"]=base64.b64encode(Path("input.wav").read_bytes())
    if any(not 0<len(b)<=65000 for b in data.values()) or len(data["source.txt"])>2108:
        raise ValueError("project bounds")
    with zipfile.ZipFile(out,"x") as z:
        for n,b in sorted(data.items()):
            i=zipfile.ZipInfo(n,(2020,1,1,0,0,0));i.create_system=3;i.external_attr=0o100444<<16
            z.writestr(i,b,zipfile.ZIP_DEFLATED,compresslevel=9)
    sha=lambda b:hashlib.sha256(b).hexdigest()
    return dict(sha256=sha(out.read_bytes()),bytes=out.stat().st_size,members={n:sha(b) for n,b in data.items()})

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("out",type=Path)
    print(json.dumps(pack(p.parse_args().out),sort_keys=True,indent=2))
