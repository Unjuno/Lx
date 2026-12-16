"""Independent NPZ and NPY-v1/v2 format and integer semantic recovery."""
import ast,base64,hashlib,io,json,struct,sys,zipfile
from pathlib import Path

OBS=[('sensor','<u2'),('ts','>i8'),('raw','>i2'),('valid','|b1')]
ST=[('sensor','<u2'),('label','<U4')]
RES=[('sensor','<u2'),('seen','<u2'),('valid','<u2'),('sum_counts','<i8'),
     ('min_ts','>i8'),('max_ts','>i8'),('value_present','|b1'),('row_present','|b1')]

def array(raw, desc, count, atom):
    assert raw.startswith(b"\x93NUMPY") and raw[7]==0 and raw[6] in (1,2)
    k=2 if raw[6]==1 else 4
    h=int.from_bytes(raw[8:8+k],"little"); i=8+k+h
    assert 0<h<=1024 and i<=len(raw) and i%64==0 and raw[i-1]==10
    header=ast.literal_eval(raw[8+k:i].decode("latin1"))
    assert set(header)=={"descr","shape","fortran_order"}
    assert header["descr"]==desc and header["fortran_order"] is False
    shape=header["shape"]
    assert (shape==() if count is None else len(shape)==1 and type(shape[0])==int and 0<=shape[0]<=count)
    n=shape[0] if shape else 1
    body=raw[i:]; assert len(body)==n*atom
    return [body[j:j+atom] for j in range(0,len(body),atom)]

def package(raw,keys):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.infolist()
        assert sorted(i.filename for i in names)==sorted(keys)
        assert all(i.compress_type==zipfile.ZIP_DEFLATED and not i.flag_bits&1 and i.file_size<=8192 for i in names)
        assert z.testzip() is None
        return {k:z.read(k) for k in keys}

def stats(in_raw,record):
    out_raw=base64.b64decode(record["archive_base64"],validate=True)
    assert record["source_sha256"]==hashlib.sha256(in_raw).hexdigest()
    assert record["archive_sha256"]==hashlib.sha256(out_raw).hexdigest()
    inp=package(in_raw,['observations.npy','stations.npy','units.npy'])
    out=package(out_raw,['statistics.npy','stations.npy','units.npy'])
    inp_meta=array(inp['stations.npy'],ST,24,18)
    out_meta=array(out['stations.npy'],ST,24,18)
    u=array(inp['units.npy'],'<U8',None,32)
    assert inp_meta==out_meta and u==array(out['units.npy'],'<U8',None,32)
    assert u[0].decode('utf-32-le').rstrip('\0')=='count/4'
    labels={}
    for m in out_meta:
        labels[int.from_bytes(m[:2],'little')]=m[2:].decode('utf-32-le').rstrip('\0')
    groups={k:[] for k in labels}
    for b in array(inp['observations.npy'],OBS,256,13):
        sensor=struct.unpack_from('<H',b)[0]; t,x,ok=struct.unpack_from('>qhB',b,2)
        assert ok in (0,1) and (ok or not x)
        groups[sensor].append((t,x,ok))
    expected=[]
    for sensor,group in groups.items():
        good=[x for t,x,ok in group if ok]; when=[t for t,x,ok in group]
        expected.append([sensor,len(group),len(good),sum(good),min(when,default=0),max(when,default=0),bool(good),bool(group)])
    actual=[]
    for b in array(out['statistics.npy'],RES,24,32):
        record1=struct.unpack_from('<HHHq',b[:14]); record2=struct.unpack_from('>qqBB',b[14:])
        assert all(flag in (0,1) for flag in record2[-2:])
        actual.append([*record1,*record2[:-2],*(bool(flag) for flag in record2[-2:])])
    assert actual==expected
    return dict(output_bytes=len(out_raw),archive_sha256=record["archive_sha256"],labels=labels,
                unit='count/4',station_rows=actual,source_rows=sum(len(x) for x in groups.values()))

if __name__=='__main__':
    print(json.dumps(stats(Path('input.npz').read_bytes(),json.load(sys.stdin)),sort_keys=True,ensure_ascii=True))
