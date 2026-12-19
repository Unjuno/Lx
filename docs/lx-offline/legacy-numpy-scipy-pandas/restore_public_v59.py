"""Restore the public v59 guest inputs from an existing GitHub checkout, never a Worker."""
import argparse
import base64
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

REPO = Path(__file__).resolve().parents[3]
REC = REPO / "recovery"
V38_SHA = "968f4739eed8cdf5f955bd2057b48458cc12772b8c7e5649afc292ee2af53719"
V39_SHA = "f6242f10e55055bb12d99aaf4e162f89f6b88509e98f0d1680ef64f1f97c0720"
LOADER = "4874b0956864e75c0b8c5cca3060853c8fdbfd1cb28d1f0a085403d06bb9c5f5"
WASM = "03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652"
PYZIP = "7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3"
FONTS = "4e7ca73111eb681e91889c923f5d646ea33d91a7356d8c3564e24522eadb8776"
SHIM = "699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9"
SHIM_NAMES = ("debug.js","fd.js","fs_mem.js","fs_opfs.js","index.js","strace.js",
              "tsconfig.tsbuildinfo","wasi.js","wasi_defs.js")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return sha256(data).hexdigest()


def meta(path):
    return json.loads(path.read_bytes())


def read(path, length):
    require(path.is_file() and not path.is_symlink(), f"missing fixed input: {path.name}")
    with path.open("rb") as stream:
        data = stream.read(length + 1)
    require(len(data) == length, f"wrong fixed length: {path.name}")
    return data


def pinned(data, size, digest, tag):
    require(len(data) == size and sha(data) == digest, f"wrong recovered bytes: {tag}")
    return data


def combine(folder, prefix, rows, size, digest):
    pieces = BytesIO()
    for i, p in enumerate(rows):
        name = f"{prefix}.part-{i:03}"
        require(p["name"] == name and type(p["bytes"]) is int and 0 < p["bytes"] <= 1024**2,
                "unexpected chunk metadata")
        data = read(folder / name, p["bytes"])
        require(sha(data) == p["sha256"], "chunk digest mismatch: " + name)
        require(pieces.tell() + len(data) <= size, "too many chunk bytes")
        pieces.write(data)
    return pinned(pieces.getvalue(), size, digest, prefix)


def members(archive, names, *, mode):
    """Extract only requested regular entries from already verified public archive bytes."""
    picked = {}
    with tarfile.open(fileobj=BytesIO(archive), mode=mode) as tar:
        for m in tar:
            if m.name not in names:
                continue
            require(m.name not in picked and m.isfile() and 0 < m.size <= names[m.name],
                    "unexpected fixed archive member: " + m.name)
            with tar.extractfile(m) as stream:
                data = stream.read(m.size + 1)
            require(len(data) == m.size, "incomplete archive member")
            picked[m.name] = data
    require(picked.keys() == names.keys(), "missing fixed archive member")
    return picked


def script(exe, *args):
    subprocess.run([sys.executable,"-IB",str(exe),*map(str,args)],check=True,timeout=40)


def restore(out, *, retain_old_optuna_compact=False):
    require(shutil.which("zstd") is not None,"zstd must already be available")
    require(not out.exists() and not out.is_symlink(),"output directory must be absent")
    with TemporaryDirectory(prefix="lx-public-v59-") as work:
        stage = Path(work)
        src = stage / "fixtures/site-wasi"
        src.mkdir(parents=True)
        recovered = stage / "recovered"
        recovered.mkdir()

        baseline = meta(REC / "manifest.json")
        require(baseline["archive_bytes"] == 35_615_669 and baseline["archive_sha256"] == V38_SHA,
                "wrong v38 recovery manifest")
        old = combine(REC/"parts","v38.tar.gz",baseline["parts"],35_615_669,V38_SHA)
        prefix = "dist/server/wasi/"
        wanted = {"stdlib.bin":20_000_000,"shim/package.json":65536,
                  **{f"shim/dist/{x}":65536 for x in SHIM_NAMES}}
        files = members(old,{prefix+x:cap for x,cap in wanted.items()},mode="r:gz")
        (src/"v38.gz").write_bytes(files[prefix+"stdlib.bin"])
        script(REPO/"scripts/pack-scipy-windows.py",src/"v38.gz",
               REC/"upstream/scipy-1.18.1-windows.py",src/"v39.gz")
        data = (src/"v39.gz").read_bytes()
        # Python 3.13+ can set the gzip OS header to 255. Accept the documented
        # Linux header only if the entire normalized published byte stream matches.
        if sha(data) != V39_SHA and data[:3] == b"\x1f\x8b\x08" and data[9] == 255:
            data = data[:9] + b"\x03" + data[10:]
        pinned(data,16_817_348,V39_SHA,"v39 gzip basis")
        # The original local Optuna case used this exact compact donor.
        old_optuna = (pinned(gzip.decompress(data),17_059_767,
                            "b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1",
                            "original Optuna compact Python ZIP")
                      if retain_old_optuna_compact else None)

        d = meta(REC/"v41-delta.json")
        require(d["base_sha256"] == V39_SHA and 0 < d["delta_bytes"] <= 20_000_000,
                "wrong v41 delta metadata")
        delta = combine(REC/"v41-parts","v41.delta",d["parts"],d["delta_bytes"],d["delta_sha256"])
        old41 = members(delta,{"python315-metered.wasm.gz":20_000_000,
                               "archive-suffix.bin":20_000_000},mode="r:")
        w = old41["python315-metered.wasm.gz"]
        require(sha(w) == d["module_gzip_sha256"],"wrong v41 native gzip")
        (src/"python315-metered.wasm.gz").write_bytes(w)
        g = bytes.fromhex(d["header_hex"]) + data[d["baseline_start"]:d["baseline_end"]] + old41["archive-suffix.bin"]
        (recovered/"l1-runtime-v41.zip.gz").write_bytes(
            pinned(g,d["final_archive_bytes"],d["final_archive_sha256"],"v41 package"))
        script(REC/"v43/restore-parts.py",REC/"v43",stage)
        for ver in ("v47","v49","v52","v54","v56"):
            script(REC/ver/"restore-delta.py",REC/ver,stage)

        spec = meta(REC/"v59/source/fixtures/site-wasi/runtime-archive.json")
        overlay = spec["python"]["suffix_overlay"]
        parts = []
        for name, wanted_part in zip(("zip-head.bin","zip-tail.bin"),overlay["parts"],strict=True):
            size = wanted_part["bytes"]
            parts.append(pinned(read(recovered/"v56"/name,size),size,wanted_part["sha256"],name))
        gzip_basis=b"".join(parts)
        require(len(gzip_basis)==overlay["compressed_bytes"] and 0<overlay["keep_bytes"]<=len(gzip_basis),
                "wrong v59 overlay bounds")
        gz=gzip_basis[:overlay["keep_bytes"]]+base64.b64decode(overlay["suffix_base64"],validate=True)
        pinned(gz,32_720_865,"4b752497c8f6c7a2cb74791a9907d722a6f1a3c9cb6f38c996893653cd04405e","v59 compressed Python")
        py=pinned(gzip.decompress(gz),33_388_683,PYZIP,"v59 Python ZIP")
        f=read(recovered/"v43/fonts.bin",4_688_955)
        pinned(f,4_688_955,"6a1ea438ca01ac19595bcd6452daa034eb68d487dc27143c3b275f6dcf9c14f8","v59 compressed plot assets")
        fonts=pinned(gzip.decompress(f),9_647_776,FONTS,"v59 plot assets")
        # The v56 executable is unchanged in v59; only this fixed public module is used.
        wasm=pinned(gzip.decompress((src/"python315-metered.wasm.gz").read_bytes()),44_926_129,WASM,"v59 WASM")
        loader=pinned(read(REC/"v43/source/fixtures/site-wasi/site-wasi-runtime.mjs",6570),
                      6570,LOADER,"v59 loader")
        shim_package=pinned(files[prefix+"shim/package.json"],1373,
                            "4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c","shim package")
        shim=[[n,sha(files[prefix+"shim/dist/"+n])] for n in SHIM_NAMES]
        require(sha(json.dumps(shim,separators=(",",":")).encode())==SHIM,"wrong shim inventory")
        out.mkdir(mode=0o700)
        (out/"shim/dist").mkdir(parents=True)
        for name, b in {"python315-metered.wasm":wasm,"python.zip":py,"plot-assets.bin":fonts,
                        "site-wasi-runtime.mjs":loader,"shim/package.json":shim_package,
                        **{"shim/dist/"+n:files[prefix+"shim/dist/"+n] for n in SHIM_NAMES}}.items():
            with (out/name).open("xb") as dst:
                dst.write(b)
        if old_optuna is not None:
            with (out/"old-optuna-python.zip").open("xb") as dst:
                dst.write(old_optuna)
    print("restored fixed public v59 guest inputs; no worker, credentials or Sites calls")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--retain-old-optuna-compact",action="store_true",
                        help="also save the compact donor of the original public Optuna fixture")
    args=parser.parse_args()
    restore(args.output.resolve(),retain_old_optuna_compact=args.retain_old_optuna_compact)
