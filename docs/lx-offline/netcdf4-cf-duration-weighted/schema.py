"""Derive a zero-payload, one-chunk template from pinned libnetcdf-C output."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import zlib
from native_nc import MARKERS

SOURCE="1e4bbd641aa33c841bcb527b724c4de4faf3a58a8af1d268562d459ea3999bbd"
KEYS=("window","station","window_bounds","coverage_seconds")


def need(ok,name):
    if not ok: raise ValueError(name)


def build(raw):
    need(sha256(raw).hexdigest()==SOURCE and raw[:12]==b"\x89HDF\r\n\x1a\n\x02\x08\x08\0",
         "pinned little-endian HDF5 v2 template")
    need(struct.unpack_from("<Q",raw,28)[0]==len(raw),"static template EOF")
    start=raw.find(b"TREE\x01")
    need(start>=0 and raw.count(b"TREE\x01")==1 and raw[start+5:start+8]==b"\0\1\0","single chunk Btree")
    size,mask=struct.unpack_from("<II",raw,start+24)
    old=struct.unpack_from("<Q",raw,start+56)[0]
    need(mask==0 and raw[start+32:start+56]==bytes(24),"single root chunk at coordinates zero")
    plain=b"".join(zlib.decompress(raw[old:old+size])[j::6] for j in range(6))
    need(tuple(MARKERS["temperature_mean"])==struct.unpack("<6d",plain),"independent known template markers")
    result=bytearray(raw)
    slots={}
    for k in KEYS:
        seed=struct.pack("<"+"i"*len(MARKERS[k]),*MARKERS[k])
        need(raw.count(seed)==1,"unique payload slot "+k)
        pos=raw.index(seed)
        slots[k]=[pos,len(MARKERS[k])]
        result[pos:pos+len(seed)]=bytes(len(seed))
    result[old:old+size]=bytes(size)
    for i,n in ((28,8),(44,4),(start+24,4),(start+56,8)):
        result[i:i+n]=bytes(n)
    return dict(template_b64=b64encode(zlib.compress(result,9)).decode("ascii"),
                template_sha256=sha256(result).hexdigest(),bytes=len(result),slots=slots,
                chunk_key_size=start+24,chunk_pointer=start+56,superblock_eof=28,superblock_checksum=44)


if __name__=="__main__":
    print(json.dumps(build(Path(sys.argv[1]).read_bytes()),sort_keys=True,separators=(",",":")))
