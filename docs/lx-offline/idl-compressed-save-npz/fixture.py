"""Create altered numeric values in actual compressed records from official SciPy fixture."""
from hashlib import sha256
from pathlib import Path
import struct,zlib

CELLS={0:4,1:1,4:-2,21:-3,23:17,211:16,332:-11,555:8,144:9,903:-1,1178:120,1439:-100}
BASE="1feee973e442431e72ebf21b1e4d6107a39f9e1bee3f25ba109ab813023d88c7"

def make(values=CELLS):
    original=Path("original.sav").read_bytes()
    assert sha256(original).hexdigest()==BASE
    p=4; result=bytearray(original[:4])
    while p<len(original):
        kind,end,hi,aux=struct.unpack_from(">IIII",original,p)
        assert hi==0
        if kind==6:
            result.extend(original[p:])
            break
        raw=zlib.decompress(original[p+16:end])
        if kind==2 and raw[4:11]==b"ARRAY5D":
            assert len(raw)==5848 and not any(raw[88:])
            data=bytearray(raw)
            for i,v in values.items():struct.pack_into(">f",data,88+4*i,v/4)
            payload=zlib.compress(data,9)
        else: payload=original[p+16:end]
        result.extend(struct.pack(">IIII",kind,len(result)+16+len(payload),0,aux))
        result.extend(payload)
        p=end
    return bytes(result)
if __name__=="__main__":Path("input.sav").write_bytes(make())
