"""Insert the static L1 help in a disposable local dashboard; no build or deployment."""
from pathlib import Path
import argparse

ANCHOR = b'\n<p id="notice" role="status">'
GUIDE = b'aria-labelledby="l1-purpose"'

def insert(content: bytes, section: bytes) -> bytes:
    if content.count(ANCHOR)!=1 or GUIDE in content or section.count(GUIDE)!=1:
        raise ValueError("Expected one L1 status marker and no prior introduction")
    return content.replace(ANCHOR,b"\n"+section.rstrip(b"\r\n")+ANCHOR,1)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("dashboard",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    src=a.dashboard.read_bytes()
    section=Path(__file__).with_name("l1-help-section.html").read_bytes()
    updated=insert(src,section)
    with a.output.open("xb") as f:
        f.write(updated)
