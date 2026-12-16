import hashlib
from pathlib import Path
PINS={
  "sklearn/mixture/_base.py": "ebb069a1ff56300c50fd9c5aa0353dc7ef5f4a0f",
  "sklearn/mixture/_gaussian_mixture.py": "98ade2089e273f9ad566c4bb2b70def279aba89c"
}
def closure(root):
    out={"sklearn/mixture/__init__.py":b"from ._gaussian_mixture import GaussianMixture\n"}
    for n,pin in PINS.items():
        raw=(Path(root)/n).read_bytes()
        assert hashlib.sha1(b"blob %d\0"%len(raw)+raw).hexdigest()==pin
        if n.endswith("_base.py"):
            # Defer only optional initialization imports; exact numerical bodies stay unchanged.
            for imp,cond in [(b"from .. import cluster",b'        if self.init_params == "kmeans":\n'),
                             (b"from ..cluster import kmeans_plusplus",b'        elif self.init_params == "k-means++":\n')]:
                assert raw.count(imp+b"\n")==1 and raw.count(cond)==1
                raw=raw.replace(imp+b"\n",b"").replace(cond,cond+b"            "+imp+b"\n")
        out[n]=raw
    return out
