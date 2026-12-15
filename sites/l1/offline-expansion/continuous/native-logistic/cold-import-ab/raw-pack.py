"""Method-only LX ZIP repack. Run --self-test without any LX binaries."""
import argparse
import hashlib
import io
import struct as st
from pathlib import Path
import zipfile as z

BASE = '21d21bed218b8895e3ff289abbcf2fca1254989e3f7ebc84104f5c3beb90be56'
PACKED = '1af9f7925f9e8d72a2bf23619c6e758473bc791d9bed19cbced10745b73f5953'
def sha(b): return hashlib.sha256(b).hexdigest()
def require(ok, message):
    if not ok:
        raise ValueError(message)
def target(i):
    return i.filename.startswith('sklearn/') and i.filename.endswith(('.py','.pyc'))

def repack(raw, expected):
    get=lambda p,fmt:st.unpack_from('<'+fmt,raw,p)
    with z.ZipFile(io.BytesIO(raw)) as old:
        entries=old.infolist()
        names=old.namelist()
        require(bool(entries) and len(set(names))==len(entries),'inventory')
        loc=[i.header_offset for i in entries]+[old.start_dir]
        require(loc[0]==0 and loc==sorted(set(loc)),'local offsets')
        data=bytearray()
        directory=bytearray()
        c=loc[-1]
        changes=0
        meta=('date_time','flag_bits','comment','extra','create_system','create_version',
              'extract_version','internal_attr','external_attr','CRC')
        for idx,i in enumerate(entries):
            p,q=loc[idx:idx+2]
            r=bytearray(raw[p:q])
            require(r[:4]==b'PK\x03\x04' and raw[c:c+4]==b'PK\x01\x02','header signature')
            end=c+46+sum(get(c+28,'HHH'))
            d=bytearray(raw[c:end])
            c=end
            require(st.unpack_from('<I',d,42)[0]==p,'central offset')
            st.pack_into('<I',d,42,len(data))
            if target(i):
                payload=old.read(i)
                h=30+sum(get(p+26,'HH'))
                pos=h+i.compress_size
                require(i.compress_type==8 and not i.flag_bits&9 and pos<=len(r),'target method/flags/size')
                require(get(p+8,'H')==(8,) and get(p+18,'II')==(i.compress_size,i.file_size),'local sizes')
                st.pack_into('<H',r,8,0)
                st.pack_into('<I',r,18,len(payload))
                st.pack_into('<H',d,10,0)
                st.pack_into('<I',d,20,len(payload))
                r=r[:h]+payload+r[pos:]
                changes+=1
            data+=r
            directory+=d
        require(changes==expected and raw[c:c+4]==b'PK\x05\x06','change count or EOCD')
        end=bytearray(raw[c:])
        require(len(end)==22+len(old.comment) and get(c+20,'H')==(len(old.comment),),'EOCD length')
        require(get(c+4,'HHHHII')==(0,0,len(entries),len(entries),len(directory),old.start_dir),'EOCD fields')
        st.pack_into('<I',end,16,len(data))
        data+=directory+end
        with z.ZipFile(io.BytesIO(data)) as new:
            require(new.namelist()==names and new.comment==old.comment,'inventory changed')
            nloc=[i.header_offset for i in new.infolist()]+[new.start_dir]
            for k,(i,j) in enumerate(zip(entries,new.infolist(),strict=True)):
                require(old.read(i)==new.read(j),'member bytes changed')
                require(all(getattr(i,m)==getattr(j,m) for m in meta),'metadata changed')
                require(j.compress_type==(0 if target(i) else i.compress_type),'method changed')
                if not target(i):
                    require(raw[loc[k]:loc[k+1]]==data[nloc[k]:nloc[k+1]],'untouched local record changed')
    return bytes(data)

def fixture(duplicate=False):
    f=io.BytesIO()
    with z.ZipFile(f,'w',compression=z.ZIP_DEFLATED,allowZip64=False) as a:
        a.comment=b'fixture comment'
        for n in ('sklearn/tree.py','numpy/source.py','sklearn/example.pyc','sklearn/data.bin'):
            a.writestr(n,b'0123'*91)
        if duplicate:
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',UserWarning)
                a.writestr('sklearn/tree.py',b'duplicate')
    return f.getvalue()

def self_test():
    raw=fixture()
    packed=repack(raw,2)
    require(packed==repack(raw,2),'non-deterministic')
    with z.ZipFile(io.BytesIO(packed)) as a:
        require([i.compress_type for i in a.infolist()]==[0,8,0,8],'unexpected methods')
    for bad,n in ((raw,1),(fixture(True),2),(raw[:-3],2)):
        try: repack(bad,n)
        except (ValueError,z.BadZipFile): pass
        else: raise RuntimeError('negative control admitted')
    print('PASS deterministic and ordered content/metadata + 3 rejects; no guest')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--self-test',action='store_true')
    p.add_argument('baseline',type=Path,nargs='?')
    p.add_argument('output',type=Path,nargs='?')
    a=p.parse_args()
    if a.self_test and a.baseline is None and a.output is None:
        self_test()
        return
    if a.self_test or a.baseline is None or a.output is None:
        p.error('use --self-test or specify baseline and output')
    require(a.baseline.stat().st_size==33486304,'baseline size')
    raw=a.baseline.read_bytes()
    require(sha(raw)==BASE,'baseline hash')
    packed=repack(raw,351)
    require(len(packed)==38492730 and sha(packed)==PACKED,'candidate size/hash')
    with a.output.open('xb') as f: f.write(packed)
    print(PACKED)
if __name__=='__main__': main()
