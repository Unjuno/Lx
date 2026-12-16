"""Check dozens of original stack variants and independently reject report changes."""
import json
from pathlib import Path
import random
from base64 import b64encode
from hashlib import sha256
import struct,zlib
from fixtures import fixture
from job import analyze
from oracle import audit,recover

D=Path(__file__).resolve().parent


if __name__=="__main__":
    raw=(D/"input.tif").read_bytes()
    request=(D/"request.json").read_bytes()
    out=analyze(raw,request)
    baseline=audit(out,raw,request)
    assert out==json.loads((D/"host-report.json").read_bytes())
    r=random.Random(741)
    total=planes=bad=0
    largest_packet=0
    for i in range(24):
        t,c=r.choice([(2,2),(2,3),(3,2),(2,4),(3,3),(4,2)])
        h,w=r.randint(3,9),r.randint(3,9)
        symbols=[f"C{k+1}_{i}" for k in range(c)]
        b=fixture(t=t,c=c,h=h,w=w,dx="0.3501",dy="0.712",dt="45.75",
                  channels=symbols,compression=i%2==0)
        x,y=r.randrange(w-1),r.randrange(h-1)
        q=json.dumps(dict(x=x,y=y,width=w-x,height=h-y),separators=(",",":")).encode()
        result=analyze(b,q)
        check=audit(result,b,q)
        total+=check["pixels"]; planes+=check["planes"]
        largest_packet=max(largest_packet,len(json.dumps(result,separators=(",",":"),sort_keys=True).encode())+1)
    for q in (b'{"x":2,"x":1,"y":1,"width":3,"height":4}',
              b'{"x":true,"y":1,"width":3,"height":4}',
              b'{"x":5,"y":1,"width":3,"height":4}',
              b'{"x":1,"y":1,"width":1,"height":4}',
              b'{"x":1,"y":-1,"width":3,"height":4}'):
        try: analyze(raw,q)
        except ValueError: bad+=1
        else: raise AssertionError(q)
    for b in (raw[:10],raw.replace(b"XYZCT",b"XYTCZ"),raw.replace(b"Signal1",b"Signal2"),
              raw.replace(b'PhysicalSizeXUnit="&#181;m"',b'PhysicalSizeXUnit="&#181;X"')):
        try: analyze(b,request)
        except ValueError: bad+=1
        else: raise AssertionError("bad TIFF accepted")
    returned=recover(out)
    def repack(new):
        return dict(out,ome_bytes=len(new),ome_sha256=sha256(new).hexdigest(),
                    payload=b64encode(zlib.compress(new,9)).decode("ascii"))
    assert b"Signal1" in returned
    changed=returned.replace(b"Signal1",b"SignalX")
    bits=bytearray(returned)
    ifd=struct.unpack_from("<I",bits,4)[0]
    for i in range(struct.unpack_from("<H",bits,ifd)[0]):
        entry=ifd+2+12*i
        if struct.unpack_from("<H",bits,entry)[0]==258:
            struct.pack_into("<H",bits,entry+8,8)
            break
    for e in (dict(out,axes="CTYX"),dict(out,first_to_last_delta=[0,0]),
              dict(out,shape=[2,2,3,4]),repack(changed),repack(bytes(bits))):
        try: audit(e,raw,request)
        except ValueError: bad+=1
        else: raise AssertionError("tampered output accepted")
    print(json.dumps(dict(baseline=baseline,host_variant_stacks=24,variant_pixels=total,
                          variant_planes=planes,largest_variant_transport_bytes=largest_packet,
                          rejections=bad),sort_keys=True))
