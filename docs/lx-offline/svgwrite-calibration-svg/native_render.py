"""External host renderer of the pinned SVG, never a guest."""
import base64, hashlib, json, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image
r=json.load(sys.stdin)
data=base64.b64decode(r["svg_base64"],validate=True)
assert hashlib.sha256(data).hexdigest()==r["svg_sha256"]
with tempfile.TemporaryDirectory() as folder:
    source=Path(folder)/"input.svg"; target=Path(folder)/"result.png"
    source.write_bytes(data)
    p=subprocess.run(["inkscape",str(source),"--export-type=png","--export-filename="+str(target)],capture_output=True,timeout=20,check=True)
    d=Image.open(target).convert("RGBA")
    assert d.size==(300,220)
    coords=[(38,130),(78,116),(138,100),(138,88),(238,72)]
    px=[d.getpixel(x) for x in coords]
    assert px==[(41,99,113,255),(255,255,255,255),(41,99,113,255),(41,99,113,255),(41,99,113,255)]
    q=subprocess.run(["inkscape","--version"],capture_output=True,text=True,timeout=5,check=True)
    print(json.dumps(dict(renderer=q.stdout.strip(),size=d.size,centers=coords,rgba=px,svg_sha256=r["svg_sha256"]),sort_keys=True))

