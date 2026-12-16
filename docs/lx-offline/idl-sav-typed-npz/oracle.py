"""Independent IDL fixture-slot and NPZ typed bytes validation, no NumPy/SciPy."""
from ast import literal_eval
from base64 import b64decode
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
import json,struct,sys,zipfile
from pathlib import Path

def npy(b,descr,shape,payload):
    assert b[:8]==b'\x93NUMPY\1\0'
    i=10+int.from_bytes(b[8:10],"little")
    cfg=literal_eval(b[10:i].decode("ascii"))
    assert cfg==dict(descr=descr,shape=shape,fortran_order=False)
    assert b[i:]==payload

def verify(raw,result):
    assert raw.startswith(b'SR\x00\x04')
    # Follow audited IDL record boundaries independently from the application.
    tokens=[]; pos=4
    while True:
        kind,offset,hi,_=struct.unpack_from('>IIII',raw,pos)
        assert hi==0 and (not offset or pos+16<=offset<=len(raw))
        tokens.append((pos,kind))
        if kind==6:
            assert pos+16==len(raw) and offset==0
            break
        pos=offset
    assert tokens==[(4,10),(1092,14),(1144,19),(2016,2),(2564,6)]
    assert raw[2036:2042]==b"ARRAYS"
    a=raw[2478:2480]+raw[2482:2484]+raw[2486:2488]
    b=raw[2488:2504]; c=raw[2504:2520]
    labels=[raw[2528:2534],raw[2544:2549],raw[2560:2564]]
    cs=struct.unpack(">ffff",c)
    powers=[]
    for pos in (0,2):
        p=16*(Fraction(cs[pos])**2+Fraction(cs[pos+1])**2)
        assert p.denominator==1
        powers.append(p.numerator)
    out=b64decode(result["base64"],validate=True)
    assert result["npz_sha256"]==sha256(out).hexdigest() and result["source_sha256"]==sha256(raw).hexdigest()
    with zipfile.ZipFile(BytesIO(out)) as z:
        assert z.testzip() is None and z.namelist()==[x+".npy" for x in ("A","B","C","D","power_sixteenths","schema")]
        for name,d,sh,data in (("A",">i2",(3,),a),("B",">f4",(4,),b),("C",">c8",(2,),c),
                               ("D","|S6",(3,),b"".join(s.ljust(6,b"\0") for s in labels)),
                               ("power_sixteenths","<i8",(2,),struct.pack("<qq",*powers)),
                               ("schema","|S10",(),b"IDL/ARRAYS")):
            npy(z.read(name+".npy"),d,sh,data)
    return dict(input_sha256=sha256(raw).hexdigest(),output_sha256=sha256(out).hexdigest(),bytes=len(out),
                record_order=tokens,integer_values=struct.unpack(">hhh",a),float_values=struct.unpack(">ffff",b),
                complex_components=cs,labels=[p.decode('ascii') for p in labels],power_sixteenths=powers)

if __name__=="__main__":
    print(json.dumps(verify(Path("input.sav").read_bytes(),json.load(sys.stdin)),sort_keys=True))
