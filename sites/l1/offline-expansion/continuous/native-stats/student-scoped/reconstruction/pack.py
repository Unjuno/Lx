"""Reproduce the scoped ZIP without recompressing unchanged members."""
import copy
import hashlib
import io
from pathlib import Path
import struct
import sys
import zipfile

def verify(data, digest):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("asset SHA-256 mismatch")
    return data

def central(raw, pos, count):
    start = pos
    rows = []
    for _ in range(count):
        assert raw[pos:pos+4] == b'PK\x01\x02'
        length, extra, comment = struct.unpack_from('<HHH', raw, pos+28)
        assert length and extra == comment == 0
        end = pos + 46 + length
        rows.append(raw[pos:end])
        pos = end
    tail = raw[pos:]
    assert len(tail) == 22 and tail[:4] == b'PK\x05\x06'
    assert struct.unpack_from('<HHHHIIH', tail, 4) == (0,0,count,count,pos-start,start,0)
    return rows, tail

def main():
    src, facade, dst = map(Path, sys.argv[1:])
    original = verify(src.read_bytes(), "138418f6e7ff380309f35d04ee5cf0e2f93a13d31b00fe350f79465095a222f2")
    source = verify(facade.read_bytes(), "a845274baacf8ecc971929bb97fec87c69d94065ad04df0bd2ecbc53ef633feb")
    with zipfile.ZipFile(io.BytesIO(original)) as z:
        infos = z.infolist()
        names = z.namelist()
        assert len(infos) == len(set(names)) == 2767
        index = names.index("scipy/stats/__init__.py")
        entry = infos[index]
        rows, tail = central(original, z.start_dir, len(infos))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', allowZip64=False) as a:
            a.writestr(copy.copy(entry), source, zipfile.ZIP_DEFLATED, compresslevel=9)
        record = buf.getvalue()
        with zipfile.ZipFile(buf) as a:
            replacement = record[:a.start_dir]
            rows[index] = central(record, a.start_dir, 1)[0][0]
        end = infos[index+1].header_offset
        shift = len(replacement) - (end-entry.header_offset)
        local = original[:entry.header_offset] + replacement + original[end:z.start_dir]
        cd = b''.join(row[:42]+struct.pack('<I', info.header_offset+(shift if i>index else 0))+row[46:]
                      for i, (row,info) in enumerate(zip(rows,infos,strict=True)))
        out = local + cd + tail[:12] + struct.pack('<II',len(cd),len(local)) + tail[20:]
    verify(out, "57c1202c690f6456dd70efc59d5fce4c65fe9ebe19b60abc68e6698a6dec5fb2")
    with dst.open('xb') as f:
        f.write(out)

if __name__ == '__main__':
    main()
