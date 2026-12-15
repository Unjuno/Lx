"""Actual ImageIO/tifffile fixed uint16 roundtrip with native codecs disabled."""
from io import BytesIO
import json
import sys
import zipimport

DENIED = ("PIL","imagecodecs","imagecodecs_lite","cv2")
for name in DENIED:
    assert name not in sys.modules
    sys.modules[name]=None
import numpy as np
import tifffile

def check_array(array):
    assert array.shape==(4,5)
    assert array.dtype==np.dtype("uint16")
    assert array.astype("<u2",copy=False).tobytes(order="C")==PIXEL_BYTES

assert isinstance(tifffile.__loader__, zipimport.zipimporter)
assert tifffile.__loader__.archive==SOURCE_ZIPS[1]
assert tifffile.__version__=="2026.12.12"
original=np.asarray(PIXELS,dtype="<u2").reshape(4,5)
direct=BytesIO()
tifffile.imwrite(direct,original,photometric="minisblack",compression=None,metadata=None)
cast=direct.getvalue()
a=check_plain_tiff(cast)
check_array(tifffile.imread(BytesIO(cast)))

import imageio
import imageio.v3 as iio
assert isinstance(imageio.__loader__, zipimport.zipimporter)
assert imageio.__loader__.archive==SOURCE_ZIPS[0]
assert imageio.__version__=="2.38.2"
encoded=iio.imwrite("<bytes>",original,extension=".tif",plugin="tifffile",
                    photometric="minisblack",compression=None,metadata=None)
assert isinstance(encoded,bytes)
b=check_plain_tiff(encoded)
check_array(iio.imread(encoded,extension=".tif",plugin="tifffile"))
check_array(iio.imread(cast,extension=".tif",plugin="tifffile"))
check_array(tifffile.imread(BytesIO(encoded)))
backend=sys.modules["imageio.plugins.tifffile_v3"]
assert backend.__loader__.archive==SOURCE_ZIPS[0]
assert a["pixel_sha256"]==b["pixel_sha256"]
assert all(sys.modules[name] is None for name in DENIED)
print(json.dumps({"shape":[4,5],"dtype":"uint16","pixel_sha256":a["pixel_sha256"],
                  "compression":1,"standalone_tifffile":True,
                  "explicit_imageio_tifffile_plugin":True,"cross_read":True,
                  "native_codecs_loaded":False},sort_keys=True,separators=(",",":")))
