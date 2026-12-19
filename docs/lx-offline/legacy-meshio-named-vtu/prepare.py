"""Build the pinned original VTU project ZIP without fetching or launching a guest."""
import argparse
import hashlib
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

SHA = lambda b: hashlib.sha256(b).hexdigest()
KNOWN_PROFILE = "642ef78794107a42eaf94ea9f44ebd1000ac608c19988feedd35d695e6a6dcb7"
KNOWN_PROJECT = "1d7fd6ccd0001d17ea8b10b33a8190d2702d70d300a950226c98dc20327a117a"
SOURCE_BUILD = "3759b8b596ffbe998e303587a13ac044899dce72ecf2919f911bcaaeeaf51ba2"
ENTRY = Path(__file__).with_name("lx_fixed_triangle.py")

def pack(upstream, builder):
    if SHA(builder.read_bytes()) != SOURCE_BUILD:
        raise ValueError("expected the reviewed meshio-vtu/build.py")
    with tempfile.TemporaryDirectory() as work:
        profile = Path(work) / "vtu.zip"
        subprocess.run([sys.executable, "-IB", builder, upstream, profile], check=True)
        raw = profile.read_bytes()
    if len(raw) != 71156 or SHA(raw) != KNOWN_PROFILE:
        raise ValueError("wrong pinned VTU source profile")
    payload = BytesIO()
    with zipfile.ZipFile(BytesIO(raw)) as base, zipfile.ZipFile(payload, "x") as zipped:
        files = {name: base.read(name) for name in base.namelist()}
        if len(files) != 13 or ENTRY.name in files:
            raise ValueError("wrong original source profile inventory")
        files[ENTRY.name] = ENTRY.read_bytes()
        for name, content in sorted(files.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            zipped.writestr(info, content)
    data = payload.getvalue()
    if len(data) != 72794 or SHA(data) != KNOWN_PROJECT:
        raise ValueError("wrong project bytes")
    return data

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("upstream", type=Path, help="verified meshio v5.3.5 source root")
    ap.add_argument("output", type=Path, help="new local ZIP, never overwrite")
    ap.add_argument("--builder", type=Path,
                    default=Path(__file__).resolve().parent.parent / "meshio-vtu" / "build.py")
    cli = ap.parse_args()
    data = pack(cli.upstream.resolve(), cli.builder.resolve())
    with cli.output.open("xb") as f:
        f.write(data)
    print(f"{len(data)} bytes SHA-256 {SHA(data)}; no guest")
