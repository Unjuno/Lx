"""Validate extracted upstream Simpson with donor Python helpers and host NumPy."""
import sys
from hashlib import sha256
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from types import ModuleType
from zipfile import ZipFile
import numpy
import runpy

archive=Path(sys.argv[1])
if sha256(archive.read_bytes()).hexdigest()!="4906224b873f202456548265a5f85ee62da67cf45c511c145b2325af86eeaeb6":
    raise ValueError("wrong exact donor overlay")
with TemporaryDirectory() as path, ZipFile(archive) as z:
    for n in z.namelist():
        if n.startswith("scipy/") and n.endswith(".py"):
            if ".." in PurePosixPath(n).parts:raise ValueError("unsafe member")
            z.extract(n,path)
    scipy=ModuleType("scipy")
    scipy.__path__=[str(Path(path)/"scipy")]
    sys.modules["scipy"]=scipy
    from scipy.version import version
    scipy.__version__=version
    runpy.run_path(str(Path(__file__).with_name("host_check.py")),run_name="__main__")
