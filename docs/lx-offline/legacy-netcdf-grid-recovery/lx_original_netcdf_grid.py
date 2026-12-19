"""Bounded writer for the original fixed 3×4 signed grid in NetCDF4 format."""
import base64
import hashlib
import json
import os
import struct
import zlib
from pathlib import Path

PREFIX_SHA = "4949b68d092af2e1e0e8c4eefa6ec36154d3e23f636b6b356378c050d75adfd0"
FULL_SHA = "f6868cfa8a9a95e0298ea143d79cae4ca510143269597b48759291e1c54cd5e2"
sha = lambda raw: hashlib.sha256(raw).hexdigest()

def dense_grid_bytes(template):
    if not template.endswith(b'\n') or template.count(b'\n')!=1:
        raise ValueError('unexpected metadata text framing')
    meta = base64.b64decode(template[:-1],validate=True)
    d = zlib.decompressobj()
    prefix = d.decompress(meta,8761)
    if len(prefix)!=8760 or not d.eof or d.unused_data or sha(prefix)!=PREFIX_SHA:
        raise ValueError("unexpected fixed empty metadata template")
    values=tuple(range(12))
    words=struct.pack("<12i",*values)
    shuffled=b"".join(words[i::4] for i in range(4))
    chunk=zlib.compress(shuffled,4)
    if len(chunk)!=23:
        raise ValueError("not the prescribed fixed chunk extent")
    output=prefix+chunk
    if sha(output)!=FULL_SHA:
        raise ValueError("netCDF4 output differs from pinned independent fixture")
    return output

def main():
    from zipfile import ZipFile
    with ZipFile("/work/project.zip") as project:
        template=project.read("empty_metadata.b64.txt")
    payload=dense_grid_bytes(template)
    names=json.loads(os.environ["L1_OUTPUT_FDS"])
    fd=names["netcdf_grid"]
    if type(fd) is not int or fd<3:
        raise ValueError("named output channel mismatch")
    remaining=memoryview(payload)
    while remaining:
        sent=os.write(fd,remaining)
        if sent<=0:
            raise ValueError("named output write did not complete")
        remaining=remaining[sent:]
    print(json.dumps({"shape":[3,4],"sum":66,"compressed":True,"bytes":len(payload),"sha256":sha(payload)},sort_keys=True))

if __name__=="__main__":
    main()
