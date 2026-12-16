"""Host-only source and shape checks; no guest or package build."""
import json
from pathlib import Path
import random
import struct
import sys
import types
from hashlib import sha256
from scipy.io import readsav as desktop_read
from adapt import source

module = types.ModuleType("stream_idl")
sys.modules[module.__name__] = module
source_bytes=source()
exec(compile(source_bytes,"<verified upstream SciPy IDL stream>","exec"),module.__dict__)
from job import process
from oracle import verify

original=Path("original.sav").read_bytes()
rng=random.Random(2478)
host_result = verify(original,process(original))
native=desktop_read(Path("original.sav"),python_dict=True)["arrays"][0]
assert native[0].tolist()==host_result["integer_values"] or tuple(native[0])==host_result["integer_values"]
assert tuple(native[1])==host_result["float_values"] and [x.decode() for x in native[3]]==host_result["labels"]
assert tuple(v for c in native[2] for v in (c.real,c.imag))==host_result["complex_components"]
counter=0
for n in range(40):
    buf=bytearray(original)
    for off in (2478,2482,2486):struct.pack_into(">h",buf,off,rng.randrange(-32768,32768))
    struct.pack_into(">ffffffff",buf,2488,*(rng.randrange(-1000,1000)/4 for _ in range(8)))
    for lo,hi in [(2528,2534),(2544,2549),(2560,2564)]:
        buf[lo:hi]=bytes(rng.randrange(32,127) for _ in range(hi-lo))
    rv=verify(bytes(buf),process(bytes(buf)))
    assert len(rv["labels"])==3
    counter+=12
bad=[original[:-1],original+b"\0"]
for pos in (1,2,33,2023,2140,2476,2519,2525,2554,2579):
    mutated=bytearray(original)
    mutated[pos]^=255
    bad.append(bytes(mutated))
mutated=bytearray(original);struct.pack_into(">f",mutated,2504,0.125);bad.append(bytes(mutated))
mutated=bytearray(original);struct.pack_into(">f",mutated,2492,float('nan'));bad.append(bytes(mutated))
mutated=bytearray(original);mutated[2528]=0;bad.append(bytes(mutated))
for invalid in bad:
    try: process(invalid)
    except ValueError: pass
    else: raise AssertionError("invalid frame accepted")
print(json.dumps(dict(accepted=40,source_fields=counter,refused=len(bad),
                      adapted_sha256=sha256(source_bytes).hexdigest(),desktop_reader=desktop_read.__module__,
                      pinned=host_result),sort_keys=True,indent=2))
