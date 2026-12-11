"""Build L1 dependency ZIPs from three pinned, unmodified upstream wheels."""
import argparse
import hashlib
import io
from pathlib import Path
import re
import stat
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

BASE = "https://files.pythonhosted.org/packages/"
CATALOG = {
    "emcee-3.1.6": (
        "emcee", 47351, "f2d63752023bdccf744461450e512a5b417ae7d28f18e12acd76a33de87580cb",
        BASE+"f9/ef/2196b9bf88ffa1bde45853c72df021fbd07a8fa91a0f59a22d14a050dc04/emcee-3.1.6-py2.py3-none-any.whl",
        ("LICENSE", "AUTHORS.rst"),
    ),
    "lark-1.3.1": (
        "lark", 113151, "c629b661023a014c37da873b4ff58a817398d12635d3bbb2c5a03be7fe5d1e12",
        BASE+"82/3d/14ce75ef66813643812f3093ab17e46d3a206942ce7376d31ec2d36229e7/lark-1.3.1-py3-none-any.whl",
        ("licenses/LICENSE",),
    ),
    "patsy-1.0.2": (
        "patsy", 233301, "37bfddbc58fcf0362febb5f54f10743f8b21dd2aa73dec7e7ef59d1b02ae668a",
        BASE+"f1/70/ba4b949bdc0490ab78d545459acd7702b211dfccf7eb89bbc1060f52818d/patsy-1.0.2-py2.py3-none-any.whl",
        ("licenses/LICENSE.txt",),
    ),
}
SAFE = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_-][A-Za-z0-9_.-]*)*")

def make_bundle(name, wheel, output):
    root, size, expected, _, legal = CATALOG[name]
    with Path(wheel).open("rb") as stream:
        data = stream.read(size+1)
    if len(data) != size or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("upstream wheel size or SHA-256 mismatch")
    with ZipFile(io.BytesIO(data)) as z:
        infos = z.infolist()
        filenames = [i.filename for i in infos]
        if len(set(filenames)) != len(filenames):
            raise ValueError("duplicate source names")
        selected = {}
        for i in infos:
            n = i.filename
            if n.startswith(root+"/") and n.endswith(".py"):
                if not SAFE.fullmatch(n) or len(n)>240 or stat.S_IFMT(i.external_attr >> 16) not in (0,stat.S_IFREG):
                    raise ValueError("unsupported source entry")
                selected[n] = i
        if root+"/__init__.py" not in selected:
            raise ValueError("missing package entry")
        for f in legal:
            original = z.getinfo(name+".dist-info/"+f)
            selected["licenses/"+root+"-"+Path(f).stem+".txt"] = original
        if (len(selected)>128 or any(i.file_size>1024*1024 for i in selected.values())
                or sum(i.file_size for i in selected.values())>2*1024*1024):
            raise ValueError("L1 expanded bundle limit")
        buf = io.BytesIO()
        with ZipFile(buf,"w") as out:
            for n,i in sorted(selected.items()):
                opt=ZipInfo(n)
                opt.create_system=3
                opt.external_attr=(stat.S_IFREG|0o644)<<16
                out.writestr(opt,z.read(i),compress_type=ZIP_DEFLATED,compresslevel=9)
    bundle=buf.getvalue()
    if len(bundle)>256*1024:
        raise ValueError("L1 compressed bundle limit")
    with Path(output).open("xb") as f:
        f.write(bundle)
    return hashlib.sha256(bundle).hexdigest()

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",choices=CATALOG)
    parser.add_argument("wheel",type=Path)
    parser.add_argument("output",type=Path)
    a=parser.parse_args()
    print(make_bundle(a.package,a.wheel,a.output))
