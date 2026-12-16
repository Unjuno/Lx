"""Recover the zeroed HDF5 schema from the earlier public synthetic fixture."""
from base64 import b64decode, b64encode
from hashlib import sha256
import json
from pathlib import Path
import sys
import zlib

encoded = json.loads(Path(sys.argv[1]).read_bytes())["legacy-shape.nc"]
base = zlib.decompress(b64decode(encoded, validate=True))
if sha256(base).hexdigest() != "f6868cfa8a9a95e0298ea143d79cae4ca510143269597b48759291e1c54cd5e2":
    raise ValueError("wrong source fixture")

schema = bytearray(base[:8760])
for start, length in ((28, 8), (44, 4), (257, 16), (497, 10), (559, 4), (581, 16), (821, 10),
                      (883, 4), (905, 32), (1016, 8), (1235, 4), (1259, 8), (1381, 4), (1405, 8),
                      (1527, 4), (6168, 4), (6216, 16)):
    schema[start:start+length] = bytes(length)
print(sha256(schema).hexdigest())
print(b64encode(zlib.compress(schema, 9)).decode())
