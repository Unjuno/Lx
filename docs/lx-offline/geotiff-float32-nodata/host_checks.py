"""Independent block checks on heterogeneous Float32 GeoTIFFs and adversarial mutations."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import random
from struct import pack
import tempfile
import zlib

from fixtures import build,N,BASE
from job import analyze
from oracle import audit,recover

D=Path(__file__).resolve().parent


if __name__=="__main__":
    raw=(D/"input.tif").read_bytes()
    original=analyze(raw)
    proof=audit(original,raw)
    assert original==json.loads((D/"host-report.json").read_bytes())
    rng=random.Random(886)
    pixels=source_pixels=rejects=zeros=0
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)
        for j in range(20):
            h,w=2*rng.randrange(1,8),2*rng.randrange(1,8)
            vals=[[rng.choice([N,N,0,0,-10000,-9998,16777216,16777218,
                              rng.randrange(-32768,32768)/1024]) for _ in range(w)] for _ in range(h)]
            path=p/f"source-{j}.tif"
            build(path,vals,west=-120+j/64,north=50-j/32,dx=.03125,dy=.0625)
            b=path.read_bytes()
            results=audit(analyze(b),b)
            pixels+=results["pixels"]
            source_pixels+=results["source_pixels"]
            zeros+=results["numeric_zero"]
        for name,grid in (("odd",[[1,2,3],[4,5,6]]),("non-dyadic",[[0.1,1],[2,3]]),
                          ("out-of-range",[[100000000,1],[2,3]])):
            path=p/(name+".tif")
            build(path,grid)
            try: analyze(path.read_bytes())
            except ValueError: rejects+=1
            else: raise AssertionError(name)
    changed=[raw[:11],raw.replace(b"-9999\0",b"-9998\0"),raw.replace(pack("<HHHH",2048,0,1,4326),pack("<HHHH",2048,0,1,3857))]
    for v in changed:
        assert v!=raw
        try: analyze(v)
        except ValueError: rejects+=1
        else: raise AssertionError("changed source")
    base_output=recover(original)
    changed=base_output.replace(b"nan\x00",b"inf\x00")
    assert changed!=base_output
    fake=dict(original,tiff_sha256=sha256(changed).hexdigest(),payload=b64encode(zlib.compress(changed,9)).decode("ascii"))
    bad=[fake,dict(original,output_nodata="-9999"),dict(original,crs="EPSG:3857"),
         dict(original,mean=[[0.0,*original["mean"][0][1:]],*original["mean"][1:]]),
         dict(original,valid_counts=[[True,*original["valid_counts"][0][1:]],*original["valid_counts"][1:]])]
    for t in bad:
        try: audit(t,raw)
        except ValueError: rejects+=1
        else: raise AssertionError("fake result accepted")
    print(json.dumps(dict(baseline=proof,host_grids=20,output_pixels=pixels,source_pixels=source_pixels,
                          numeric_zero= zeros,rejects=rejects),sort_keys=True))
