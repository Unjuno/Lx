"""Independent CDF-2 header/record parser and typed append math."""
from base64 import b64decode
from hashlib import sha256
from pathlib import Path
from io import BytesIO
import json,struct,sys

def parse(blob):
    f=BytesIO(blob)
    assert f.read(4)==b'CDF\x02'
    integer=lambda:struct.unpack('>I',f.read(4))[0]
    def pad(b):
        assert f.read(-len(b)%4)==bytes(-len(b)%4)
        return b
    def name():
        n=integer()
        assert 0<n<=64
        return pad(f.read(n)).decode('ascii')
    def listing(want):
        tag,n=integer(),integer()
        assert (tag==want and n<=16) or (tag,n)==(0,0)
        return range(n)
    def attrs():
        a={}
        for _ in listing(12):
            key=name();typ=integer();n=integer()
            assert key not in a and n<=128
            if typ==2:a[key]=pad(f.read(n)).decode('ascii')
            elif typ==3:
                assert n==1
                a[key]=struct.unpack('>h',pad(f.read(2)))[0]
            else: raise AssertionError('unsupported attribute type')
        return a
    number=integer()
    assert 1<=number<=12
    dims=[(name(),integer()) for _ in listing(10)]
    assert dims==[('time',0),('station',3)]
    global_attrs=attrs()
    assert global_attrs=={"title":"mixing-chamber monitoring"}
    variables={}
    for _ in listing(11):
        key=name(); nd=integer();dims_ids=tuple(integer() for _ in range(nd));a=attrs()
        k,size,offset=struct.unpack(">IIQ",f.read(16))
        assert key not in variables
        variables[key]=(k,size,offset,dims_ids,a)
    header_end=f.tell()
    expect=dict(station_id=(3,8,(1,),{}),time=(4,4,(0,),{"units":"seconds since 1970-01-01"}),
                temp_tenths=(3,8,(0,1),{"units":"0.1 degC","_FillValue":-32768}),
                quality=(1,4,(0,1),{"description":"1 accepted, 0 invalid"}))
    assert len(variables)==len(expect)
    for key,(k,size,offset,d,a) in variables.items():
        assert (k,size,d,a)==expect[key] and offset%4==0
    station_offset=variables["station_id"][2]
    assert station_offset==header_end and blob[station_offset+6:station_offset+8]==b'\x80\x01'
    station=struct.unpack_from('>hhh',blob,station_offset)
    assert station==(77,12,42)
    # Independently reconstruct every interleaving slot using CDF-2 64-bit begin fields.
    p=header_end+8
    records={k:(w,o) for k,(_,w,o,d,_) in variables.items() if d[0]==0}
    for key,(w,o) in sorted(records.items(),key=lambda x:x[1][1]):
        assert p==o
        p+=w
    base=header_end+8
    stride=p-base
    assert stride==16 and base+number*stride==len(blob)
    out=[]
    for i in range(number):
        off=lambda k:records[k][1]+i*stride
        t=struct.unpack_from('>i',blob,off("time"))[0]
        q=struct.unpack_from('bbb',blob,off("quality"))
        x=struct.unpack_from('>hhh',blob,off("temp_tenths"))
        assert blob[off('temp_tenths')+6:off('temp_tenths')+8]==b'\x80\x00' and blob[off('quality')+3]==129
        assert all((a==0 and b==-32768) or (a==1 and -1000<=b<=2000) for a,b in zip(q,x))
        out.append([t,[None if b==0 else v for b,v in zip(q,x)]])
    assert all(a[0]<b[0] for a,b in zip(out,out[1:]))
    return out,dict(header_bytes=header_end,static_bytes=8,record_stride=stride,
                    begin_offsets={key:value[2] for key,value in variables.items()},station_order=list(station))

def verify(raw,app,obj):
    out=b64decode(obj['base64'],validate=True)
    assert obj["file_sha256"]==sha256(out).hexdigest() and obj["input_sha256"]==sha256(raw).hexdigest() and obj["append_sha256"]==sha256(app).hexdigest()
    first,start=parse(raw); actual,end=parse(out)
    expected=first+json.loads(app)["rows"]
    assert actual==expected
    counts=[sum(row[1][i] is not None for row in expected) for i in range(3)]
    sums=[sum(row[1][i] for row in expected if row[1][i] is not None) for i in range(3)]
    assert obj["valid_count"]==counts and obj["sum_tenths"]==sums
    return dict(cdf2_sha256=sha256(out).hexdigest(),output_bytes=len(out),source_records=len(first),output_records=len(actual),
                time_order=[r[0] for r in actual],counts=counts,sums_tenths=sums,typed_rows=actual,padding="verified",
                source_layout=start,output_layout=end)

if __name__=="__main__":
    print(json.dumps(verify(Path("input.nc").read_bytes(),Path("append.json").read_bytes(),json.load(sys.stdin)),sort_keys=True))
