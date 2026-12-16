"""Independent NetCDF-C native fixture generator and typed reader, host-only."""
import ctypes as c
import json
import os
import sys
from pathlib import Path
L=c.CDLL('libnetcdf.so.22')
CInt=c.c_int
PN=c.POINTER(CInt)
S=c.c_size_t
PS=c.POINTER(S)
T=c.c_char_p
def wrap(r,n,args):
    f=getattr(L,n);f.restype=r;f.argtypes=args;return f
err=wrap(T,"nc_strerror",[CInt])
api={n:wrap(CInt,'nc_'+n,t) for n,t in {
    'create':[T,CInt,PN],'open':[T,CInt,PN],'close':[CInt],'def_dim':[CInt,T,S,PN],
    'def_var':[CInt,T,CInt,CInt,PN,PN],'enddef':[CInt],
    'put_att_short':[CInt,CInt,T,CInt,S,c.POINTER(c.c_short)],'put_att_text':[CInt,CInt,T,S,T],
    'get_att_short':[CInt,CInt,T,c.POINTER(c.c_short)],'get_att_text':[CInt,CInt,T,c.c_void_p],
    'inq_attlen':[CInt,CInt,T,PS],'inq_format':[CInt,PN],'inq_unlimdim':[CInt,PN],
    'inq_dimid':[CInt,T,PN],'inq_dimlen':[CInt,CInt,PS],'inq_varid':[CInt,T,PN],'inq_vartype':[CInt,CInt,PN],
    'put_var_short':[CInt,CInt,c.POINTER(c.c_short)],'get_var_short':[CInt,CInt,c.POINTER(c.c_short)],
    'put_vara_short':[CInt,CInt,PS,PS,c.POINTER(c.c_short)],'put_vara_schar':[CInt,CInt,PS,PS,c.POINTER(c.c_int8)],
    'put_vara_int':[CInt,CInt,PS,PS,PN],'get_var_int':[CInt,CInt,PN],'get_var_schar':[CInt,CInt,c.POINTER(c.c_int8)],
}.items()}

def call(n,*args):
    code=api[n](*args)
    if code:raise ValueError(err(code).decode())

def write(path):
    x=CInt();call('create',os.fsencode(path),512,c.byref(x));nc=x.value
    def dim(name,length):
        y=CInt();call('def_dim',nc,name,length,c.byref(y));return y.value
    def var(name,typ,dimensions):
        y=CInt();call('def_var',nc,name,typ,len(dimensions),(CInt*len(dimensions))(*dimensions),c.byref(y));return y.value
    def attr_text(varid,name,text):call('put_att_text',nc,varid,name,len(text),text)
    try:
        t=dim(b'time',0);s=dim(b'station',3)
        station=var(b'station_id',3,[s])
        time=var(b'time',4,[t]); temp=var(b'temp_tenths',3,[t,s]); qc=var(b'quality',1,[t,s])
        attr_text(-1,b'title',b'mixing-chamber monitoring')
        attr_text(time,b'units',b'seconds since 1970-01-01')
        attr_text(temp,b'units',b'0.1 degC')
        attr_text(qc,b'description',b'1 accepted, 0 invalid')
        fill=c.c_short(-32768);call('put_att_short',nc,temp,b'_FillValue',3,1,c.byref(fill))
        call('enddef',nc)
        call('put_var_short',nc,station,(c.c_short*3)(77,12,42))
        t1=(S*1)(0); nt=(S*1)(2); t2=(S*2)(0,0);nt2=(S*2)(2,3)
        call('put_vara_int',nc,time,t1,nt,(CInt*2)(100,130))
        call('put_vara_short',nc,temp,t2,nt2,(c.c_short*6)(-32768,0,75,12,-32768,-6))
        call('put_vara_schar',nc,qc,t2,nt2,(c.c_int8*6)(0,1,1,1,0,1))
    finally:call('close',nc)

def read(path):
    x=CInt();call('open',os.fsencode(path),0,c.byref(x));nc=x.value
    def scalar(n,*args):
        z=CInt();call(n,nc,*args,c.byref(z));return z.value
    def counts(name):
        i=scalar('inq_dimid',name);z=S();call('inq_dimlen',nc,i,c.byref(z));return i,z.value
    def av(id_,name):
        v=S();call('inq_attlen',nc,id_,name,c.byref(v))
        buf=(c.c_char*v.value)();call('get_att_text',nc,id_,name,buf)
        return bytes(buf).decode('ascii')
    try:
        fmt=scalar('inq_format');ti,n=counts(b'time'); _,m=counts(b'station')
        assert fmt==2 and scalar('inq_unlimdim')==ti and m==3
        ids={name:scalar('inq_varid',name.encode()) for name in ('station_id','time','temp_tenths','quality')}
        assert {name:scalar('inq_vartype',i) for name,i in ids.items()}=={'station_id':3,'time':4,'temp_tenths':3,'quality':1}
        i=(c.c_short*m)();t=(CInt*n)();a=(c.c_short*(n*m))();q=(c.c_int8*(n*m))()
        for name,func,buf in [('station_id','get_var_short',i),('time','get_var_int',t),
                              ('temp_tenths','get_var_short',a),('quality','get_var_schar',q)]:
            call(func,nc,ids[name],buf)
        f=c.c_short();call('get_att_short',nc,ids['temp_tenths'],b'_FillValue',c.byref(f))
        return dict(format=fmt,time=list(t),stations=list(i),temps=list(a),quality=list(q),fill=f.value,
                    title=av(-1,b'title'),unit=av(ids['temp_tenths'],b'units'),time_unit=av(ids['time'],b'units'),
                    qc_description=av(ids['quality'],b'description'),records=n)
    finally:call('close',nc)

if __name__=='__main__':
    p=Path(sys.argv[2])
    if sys.argv[1]=='write':write(p)
    elif sys.argv[1]=='read':print(json.dumps(read(p),sort_keys=True))
    else:raise ValueError("expected write or read")
