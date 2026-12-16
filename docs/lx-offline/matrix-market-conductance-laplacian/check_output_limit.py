"""Host-only staging: a legitimate graph that exceeds the ordinary stdout cap."""
from io import BytesIO
from base64 import b64encode
from zipfile import ZipFile
from fixture import make
from job import run

raw=make(48,[(i,j,999999) for i in range(2,49) for j in range(1,i)][:256])
ordinary=BytesIO()
with ZipFile(ordinary,"w") as z:
    z.writestr("source.txt",b64encode(raw))
try:
    run(ordinary)
except ValueError as e:
    assert str(e)=="ordinary output envelope limit"
else:
    raise AssertionError("oversized output was not refused")
print("oversized result refused before stdout")
