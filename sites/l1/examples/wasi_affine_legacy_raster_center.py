import json, sys
from importlib.metadata import version
import affine, attrs
from affine import Affine
assert version('affine')=='3.0.1' and version('attrs')=='26.1.0'
if sys.platform == 'wasi':
    assert all(m.__file__.startswith('/work/dependency-') for m in (affine, attrs))
fwd=Affine.from_gdal(10.0,0.5,0.0,20.0,0.0,-0.5)
first=fwd*(0.5,0.5)
last=fwd*(3.5,3.5)
inverse=(~fwd)*last
assert first==(10.25,19.75) and last==(11.75,18.25) and inverse==(3.5,3.5)
out={'first_pixel_center':first,'last_pixel_center':last,'last_pixel_inverse':inverse}
sys.stdout.write(json.dumps(out,sort_keys=True,separators=(',',':')))
