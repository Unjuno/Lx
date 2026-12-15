import base64, ctypes as c, hashlib, os, struct, sys, tempfile, zlib
from pathlib import Path

SENTINEL = hashlib.sha512(b'LX NetCDF4 reserved chunk; not fixture input').digest()[:48]
n=c.CDLL('libnetcdf.so.22'); n.nc_strerror.restype=c.c_char_p
h=c.CDLL('libhdf5_serial.so.310')
hid=c.c_int64
for name,res,args in (
 ('H5Fopen',hid,[c.c_char_p,c.c_uint,hid]),
 ('H5Dopen2',hid,[hid,c.c_char_p,hid]),
 ('H5Dget_chunk_info_by_coord',c.c_int,[hid,c.POINTER(c.c_uint64),c.POINTER(c.c_uint),c.POINTER(c.c_uint64),c.POINTER(c.c_uint64)]),
 ('H5Dclose',c.c_int,[hid]),('H5Fclose',c.c_int,[hid])):
 f=getattr(h,name); f.restype=res; f.argtypes=args
def checked(ret):
 if ret:raise RuntimeError(ret,n.nc_strerror(ret))
def create(p):
 nc,dx,dy,v=(c.c_int() for _ in range(4))
 checked(n.nc_create(p,0x1000,c.byref(nc)))
 checked(n.nc_def_dim(nc,b'x',c.c_size_t(3),c.byref(dx)))
 checked(n.nc_def_dim(nc,b'y',c.c_size_t(4),c.byref(dy)))
 checked(n.nc_def_var(nc,b'a',4,2,(c.c_int*2)(dx.value,dy.value),c.byref(v)))
 checked(n.nc_def_var_chunking(nc,v,0,(c.c_size_t*2)(3,4)))
 checked(n.nc_def_var_deflate(nc,v,1,1,4))
 checked(n.nc_enddef(nc))
 checked(n.nc_put_var_int(nc,v,(c.c_int*12)(*struct.unpack('<12i', SENTINEL))))
 checked(n.nc_close(nc))
 return
def chunk(p):
 f=h.H5Fopen(p,0,0); assert f>=0
 d=h.H5Dopen2(f,b'a',0); assert d>=0
 mask,adr,sz=c.c_uint(),c.c_uint64(),c.c_uint64()
 assert not h.H5Dget_chunk_info_by_coord(d,(c.c_uint64*2)(0,0),c.byref(mask),c.byref(adr),c.byref(sz))
 assert not h.H5Dclose(d); assert not h.H5Fclose(f)
 return mask.value,adr.value,sz.value

def skeleton(root):
    path = Path(root, 'disposable.nc')
    create(os.fsencode(path))
    raw = path.read_bytes()
    mask, address, size = chunk(os.fsencode(path))
    assert (len(raw), mask, address, size) == (8819, 0, 8760, 59)
    assert raw[6144:6152] == b'TREE\x01\x00\x01\x00'
    assert struct.unpack_from('<I', raw, 6168)[0] == size
    assert struct.unpack_from('<Q', raw, 6200)[0] == address
    assert struct.unpack_from('<Q', raw, 28)[0] == len(raw)
    raw = bytearray(raw)
    raw[address:] = b'\x00' * size
    struct.pack_into('<I', raw, 6168, 0)
    return bytes(raw)

if __name__ == '__main__':
    assert sys.byteorder == 'little'
    with tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
        first, second = skeleton(one), skeleton(two)
    assert first == second
    print(hashlib.sha256(first).hexdigest())
    print(base64.b64encode(zlib.compress(first, 9)).decode())
