"""Independent zlib per-record parser, typed NPY payload and axis arithmetic."""
from ast import literal_eval
from hashlib import sha256
from base64 import b64decode
from io import BytesIO
from pathlib import Path
import json,struct,sys,zipfile,zlib

def records(raw):
    assert raw[:4]==b'SR\x00\x06'
    off=4; chunks=[]
    for expect,width in [(10,1072),(14,36),(19,856),(2,28),(2,24),(2,36),(2,5848),(2,532)]:
        r,end,h,skip=struct.unpack_from('>IIII',raw,off)
        assert r==expect and h==skip==0 and off+16<end<len(raw)
        z=zlib.decompressobj()
        logical=z.decompress(raw[off+16:end],width+1)
        assert z.eof and not z.unconsumed_tail and not z.unused_data and len(logical)==width
        chunks.append(logical)
        off=end
    assert raw[off:]==bytes.fromhex('00000006000000000000000000000000')
    return chunks

def array(b,descr,shape,payload):
    assert b[:8]==b'\x93NUMPY\1\0'
    off=10+int.from_bytes(b[8:10],'little')
    assert 10<off<=1024 and off%64==0 and b[off-1]==10
    values=literal_eval(b[10:off].decode("ascii"))
    assert values==dict(descr=descr,shape=shape,fortran_order=False) and b[off:]==payload

def verify(raw,record):
    chunks=records(raw)
    assert [part[4:4+part[3]] for part in chunks[3:]]==[b'I8U',b'F32',b'C64',b'ARRAY5D',b'ARRAYS']
    tensor=chunks[6][88:]
    scalar=chunks[3][24:25]; f32=chunks[4][20:24]; c64=chunks[5][20:36]
    values=struct.unpack(">1440f",tensor)
    assert len(values)==4*3*4*6*5
    sums=[sum(round(x*4) for x in values[j::5]) for j in range(5)]
    count=[sum(x!=0 for x in values[j::5]) for j in range(5)]
    out=b64decode(record["base64"],validate=True)
    assert record["npz_sha256"]==sha256(out).hexdigest() and record["input_sha256"]==sha256(raw).hexdigest()
    with zipfile.ZipFile(BytesIO(out)) as z:
        outputs=[("i8u","|u1",(),scalar),("f32",">f4",(),f32),("c64",">c16",(),c64),
                 ("array5d",">f4",(4,3,4,6,5),tensor),
                 ("last_axis_sum_quarters","<i8",(5,),struct.pack("<qqqqq",*sums)),
                 ("last_axis_nonzero","<u2",(5,),struct.pack("<HHHHH",*count))]
        assert z.testzip() is None and z.namelist()==[k+".npy" for k,d,s,p in outputs]
        for k,d,s,p in outputs:
            assert z.getinfo(k+".npy").compress_type==zipfile.ZIP_DEFLATED
            array(z.read(k+".npy"),d,s,p)
    return dict(archive_sha256=sha256(out).hexdigest(),native_npz_bytes=len(out),decompressed_bytes=sum(map(len,chunks)),
                tensors_checked=1440,ndim=5,shape=[4,3,4,6,5],source_fields=[scalar.hex(),f32.hex(),c64.hex()],
                axis_sums_quarters=sums,axis_nonzero=count)

if __name__=="__main__":
    print(json.dumps(verify(Path("input.sav").read_bytes(),json.load(sys.stdin)),sort_keys=True))
