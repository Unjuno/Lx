"""Replace a known source fragment in the exact recovered Worker entry."""
from pathlib import Path
import sys
old,new,entry=map(Path,sys.argv[1:])
before,after=old.read_bytes(),new.read_bytes()
body=entry.read_bytes()
assert before!=after and body.count(before)==1
entry.write_bytes(body.replace(before,after))
