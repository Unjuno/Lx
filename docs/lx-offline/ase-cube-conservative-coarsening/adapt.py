from hashlib import sha256
from pathlib import Path
def adapt(raw):
    old=b'    data.tofile(file_obj, sep="\\n", format="%e")'
    new=b'    file_obj.write("\\n".join("%e" % v for v in data.ravel(order="C")))'
    if raw.count(old)!=1: raise ValueError("unexpected original writer")
    convenience=b"    dct = read(filename, format=\"cube\", read_data=True, full_output=True)"
    eager=b"from ase.io import read\n"
    if raw.count(eager)!=1 or raw.count(convenience)!=1:
        raise ValueError("unexpected upstream convenience route")
    return raw.replace(old,new).replace(eager,b"").replace(convenience,b"    "+eager+convenience)
if __name__=="__main__":
    raw=Path("upstream_cube.py").read_bytes()
    print("original",sha256(raw).hexdigest())
    out=adapt(raw)
    Path("cube_stream.py").write_bytes(out)
    print("stream",sha256(out).hexdigest())
