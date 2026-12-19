"""Independently check the pinned generated HDF5 artifact with native HDF5 C."""
import base64
import ctypes as c
import hashlib
import json
from pathlib import Path

scope=Path(__file__).resolve().parent
sha=lambda data: hashlib.sha256(data).hexdigest()
start=(scope/'hdf5-a.started.json').read_bytes()
r=json.loads((scope/'hdf5-a.terminal.json').read_bytes())
assert r['state']=='terminal' and r['exit']==0 and r['guests']==1
assert r['hosted_jobs']==r['external_fetch_calls']==0
assert r['start_sha256']==sha(start)
assert r['result']['h5py']=='3.13.0' and r['result']['platform']=='emscripten'
raw=base64.b64decode(r['result']['base64'],validate=True)
assert len(raw)==r['artifact_bytes']==4049
assert sha(raw)==r['artifact_sha256']=='ac48c22986f6a8e7dfa218eade8b10fa834c353160fc6f926d748dce4e8b1ecc'
assert raw[:8]==bytes.fromhex('894844460d0a1a0a')

H=c.CDLL("libhdf5_serial.so.310")
HL=c.CDLL("libhdf5_serial_hl.so.310")
ID=c.c_int64; U=c.c_uint; N=c.c_size_t; DIM=c.c_uint64; I=c.c_int; P=c.POINTER
def fn(lib,name,result,*args):
    f=getattr(lib,name);f.restype=result;f.argtypes=args
    return f
assert fn(H,"H5open",I)()==0
handle_type=lambda name,*args: fn(H,name,ID,*args)
get_int=lambda name,*args: fn(H,name,I,*args)
close=[]
def owned(handle,closer):
    assert handle>=0
    close.append((get_int(closer,ID),handle))
    return handle
versions=[U(),U(),U()]
assert get_int("H5get_libversion",P(U),P(U),P(U))(*map(c.byref,versions))==0
libvers='.'.join(str(n.value) for n in versions)
mem=c.create_string_buffer(raw)
try:
    f=owned(fn(HL,"H5LTopen_file_image",ID,c.c_void_p,N,U)(mem,len(raw),0),"H5Fclose")
    d=owned(handle_type("H5Dopen2",ID,c.c_char_p,ID)(f,b"x",0),"H5Dclose")
    sp=owned(handle_type("H5Dget_space",ID)(d),"H5Sclose")
    typ=owned(handle_type("H5Dget_type",ID)(d),"H5Tclose")
    pl=owned(handle_type("H5Dget_create_plist",ID)(d),"H5Pclose")
    assert get_int("H5Sget_simple_extent_ndims",ID)(sp)==2
    dims=(DIM*2)()
    assert get_int("H5Sget_simple_extent_dims",ID,P(DIM),P(DIM))(sp,dims,None)==2
    assert list(dims)==[3,4]
    assert get_int("H5Tget_class",ID)(typ)==0  # H5T_INTEGER
    assert fn(H,"H5Tget_size",N,ID)(typ)==4 and get_int("H5Tget_sign",ID)(typ)==1
    assert get_int("H5Pget_layout",ID)(pl)==2  # H5D_CHUNKED
    chunk=(DIM*2)()
    assert get_int("H5Pget_chunk",ID,I,P(DIM))(pl,2,chunk)==2 and list(chunk)==[3,4]
    assert get_int("H5Pget_nfilters",ID)(pl)==1
    flags=U();used=N(8);vals=(U*8)();fname=c.create_string_buffer(64);cfg=U()
    flt=get_int("H5Pget_filter2",ID,U,P(U),P(N),P(U),N,c.c_char_p,P(U))(pl,0,c.byref(flags),c.byref(used),vals,len(fname),fname,c.byref(cfg))
    assert flt==1 and vals[0]==4 and fname.value==b"deflate"
    out=(ID*12)()
    native=ID.in_dll(H,"H5T_NATIVE_LLONG_g").value
    assert native>=0
    assert get_int("H5Dread",ID,ID,ID,ID,ID,c.c_void_p)(d,native,0,0,0,out)==0
    assert list(out)==list(range(12)) and sum(out)==66
    assert list(out)==sum(r["result"]["values"],[])
finally:
    for fnc,arg in reversed(close):
        assert fnc(arg)==0
print(json.dumps({'dataset':'x','shape':[3,4],'chunks':[3,4],'values':list(out),
                  'dtype':'signed Int32','filter':'DEFLATE','level':4,'sum':sum(out),
                  'native_hdf5':libvers,'sha256':sha(raw),'guests_started':0},sort_keys=True))
