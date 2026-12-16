"""Prove actual archived svgwrite code against installed wheel RECORD, not a direct wheel fetch."""
from importlib.metadata import distribution
from zipfile import ZipFile
from hashlib import sha256
from base64 import urlsafe_b64encode
from pathlib import Path
import json,sys
d=distribution('svgwrite')
assert d.version=='1.4.3'
record={str(p):p for p in d.files if str(p).startswith('svgwrite/') and str(p).endswith('.py')}
with ZipFile(sys.argv[1]) as z:
    archived={n:z.read(n) for n in z.namelist() if n.startswith('svgwrite/') and n.endswith('.py')}
    assert set(record)==set(archived) and len(record)==32
    entries={}
    for p,b in archived.items():
        r=record[p]
        digest=sha256(b)
        assert d.locate_file(r).read_bytes()==b
        assert r.hash.mode=='sha256' and urlsafe_b64encode(digest.digest()).rstrip(b'=').decode()==r.hash.value
        entries[p]=digest.hexdigest()
    license=sha256(z.read('svgwrite-1.4.3.dist-info/LICENSE.TXT')).hexdigest()
print(json.dumps(dict(version=d.version,source="archived runtime vs installed official wheel RECORD, not direct wheel regeneration",
                      archived_python_module_sha256=entries,license_sha256=license,
                      runtime_zip=sha256(Path(sys.argv[1]).read_bytes()).hexdigest()),sort_keys=True,indent=2))
