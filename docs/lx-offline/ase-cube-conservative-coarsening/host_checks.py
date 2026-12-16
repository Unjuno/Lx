from ase.io.cube import read_cube,write_cube
import io
import json
from tempfile import TemporaryFile
from fixture import make
from job import process
from oracle import verify
raw=make()
proof=verify(raw,process(raw))
for offset in range(24):
    src=make(offset)
    observed=process(src)
    verify(src,observed)
    native=read_cube(io.StringIO(observed["cube"]))
    with TemporaryFile(mode="w+") as f:
        write_cube(f,native["atoms"],native["data"],native["origin"],comment="LX conservative 2x2 density coarsening")
        f.seek(0)
        assert f.read()==observed["cube"]
bad=[b'',raw[:-1],raw+b'0.000\n',raw.replace(b'OUTER LOOP: X',b'OUTER LOOP: Z'),raw.replace(b'2 0.125',b'-2 0.125'),
     raw.replace(b'2 0.125 -0.25 0.5',b'2 0.125 -0.25 0.5 2'), raw.replace(b'4 0.5 0.125',b'-4 0.5 0.125'),
     raw.replace(b'4 0.5 0.125',b'4 0.5 0.126'),raw.replace(b'0.000000',b'NaN'),raw.replace(b'0.000000',b'0.000001'),
     raw.replace(b'0.000000',b'-1.000000'),raw.replace(b'0.000000',b'9.000000'), raw.replace(b'\n',b'\r\n')]
for src in bad:
    assert src!=raw
    try: process(src)
    except ValueError: continue
    raise AssertionError("out-of-scope source accepted")
print(json.dumps(dict(baseline=proof,variants=24,voxel_checks=1440,refusals=len(bad),unmodified_ase_writer_exact_control=True),sort_keys=True))
