"""Receipt gate for rejected export; no guest, no binary payload output."""
import base64
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import zlib

RAW="67456183f8bf1939f3abca01c1ea96fd80d69f4e58f9caaf0579d9ea25ea54d8"
SOURCE="1ffcbdd4ef822e445c25a6fcb14e1a043bcd705c636abfd1e537492d79322fe4"
WASM="57725f4dbeb6cff303383e0ed5823f57bd3b3c0298b915ee5d8c8e65370a7db7"
ZIP="17e4ab661d118734e07537a1113f74bebb1fdeaa1f06d87e392cfe861e48a79e"
DECODER="f3bb8b2c1fab9cf0702adbb37baa4b4d2cdb73718478ac41281e1e38121343f0"
CAP=4000
H=lambda b:hashlib.sha256(b).hexdigest()
if len(sys.argv) not in (3,4):
    raise SystemExit("usage: verify_oversize DATASET PRIOR_DECODER [EXACT_RECEIPT]")
raw=Path(sys.argv[1]).read_bytes()
assert len(raw)==65536 and H(raw)==RAW
# Independently verify the complete finite f64LE input, not just the claimed pin.
for i,(value,) in enumerate(struct.iter_unpack("<Q",raw)):
    entropy=hashlib.sha256(b"lx-bounded-export-counter-v1\x00"+i.to_bytes(8,"little")).digest()
    expected=0x3ff0000000000000|(int.from_bytes(entropy[:8],"little") & ((1<<52)-1))
    assert value==expected and (value>>52)==0x3ff
comp=zlib.compress(raw,9)
assert len(comp)>50000
decoder=Path(sys.argv[2]).read_bytes()
assert H(decoder)==DECODER
prefix=decoder.decode("utf-8").split('if len(sys.argv)==1:',1)[0]
namespace={}
exec(compile(prefix,"verified-previous-decoder-definitions","exec"),namespace)
namespace["RAW"],namespace["expected"]=RAW,raw
frame=namespace["craft"]
recover=namespace["recover"]
big=frame(comp)
assert len(big)>CAP
bad_comp=comp[:1000]
attacks=(("whole_over_budget",big),("first_4000_bytes",big[:CAP]),
    ("truncated_forced_newline",big[:CAP-1]+b"\n"),("json_and_hash_valid_but_zlib_incomplete",frame(bad_comp)))
rejections={}
for label,packet in attacks:
    try:
        recover(packet)
    except (ValueError,zlib.error) as e:
        rejections[label]=type(e).__name__+":"+str(e)
    else:
        raise AssertionError(label+" was incorrectly accepted")
assert rejections["whole_over_budget"]=="ValueError:packet size/framing"
assert rejections["first_4000_bytes"]=="ValueError:packet size/framing"
assert rejections["truncated_forced_newline"].startswith("JSONDecodeError:")
assert rejections["json_and_hash_valid_but_zlib_incomplete"]=="ValueError:zlib length or terminal"
def show(obj):
    print(json.dumps(obj,allow_nan=False,sort_keys=True,separators=(",",":")))
if len(sys.argv)==3:
    show({"host_only":True,"fixture_sha256":RAW,"fixture_bytes":len(raw),"compressed_bytes":len(comp),
       "prospective_stdout_bytes":len(big),"stdout_cap_bytes":CAP,"attempted_partial_decoder_rejections":rejections})
    sys.exit(0)

receipt=Path(sys.argv[3]).read_bytes()
r=json.loads(receipt)
assert r["scope"]=="offline_restored_LX_WASI_oversize_f64_export_rejected" and r["guest_starts"]==1
assert r["interrupted_fixture_replayed"] is False and r["source_sha256"]==SOURCE
assert r["candidate_wasm_sha256"]==WASM and r["candidate_zip_sha256"]==ZIP and r["candidate_zip_bytes"]==17168097
assert r["dataset_sha256"]==RAW and r["dataset_bytes"]==65536
assert r["wasm_limits"]=={"memory":{"min":640,"max":1536},"autostart":False}
assert r["stdout_cap_bytes"]==CAP
assert r["exit_code"]==1 and r["termination"] is None
assert r["stdout"]=="" and r["stdout_bytes"]==0 and r["stdout_sha256"]==H(b"")
assert r["fuel_cap"]==650000000 and 0<r["fuel_used"]<=r["fuel_cap"]
err=r["stderr"]
assert isinstance(err,str) and r["stderr_bytes"]==len(err.encode("utf-8"))<2000
assert r["stderr_sha256"]==H(err.encode("utf-8"))
line=err.splitlines()[0]
match=re.fullmatch(r"export_refused raw=(\d+) compressed=(\d+) packet=(\d+) cap=(\d+)",line)
assert match and tuple(map(int,match.groups()))==(65536,len(comp),len(big),CAP)
assert err.splitlines()[-1]=="AssertionError: complete output envelope exceeds pinned offline stdout ceiling"
show({"status":"PASS_EXPECTED_REJECTION","guest_exit_code":r["exit_code"],"stdout_bytes":r["stdout_bytes"],
    "stderr_bytes":r["stderr_bytes"],"stderr_sha256":r["stderr_sha256"],"guest_diagnostic":line,
    "prospective_packet_bytes":len(big),"cap_bytes":CAP,"compressed_bytes":len(comp),"compressed_sha256":H(comp),
    "fixture_bytes":len(raw),"fixture_sha256":RAW,"partial_decoder_rejections":rejections,
    "receipt_sha256":H(receipt),"fuel_used":r["fuel_used"],"fuel_cap":r["fuel_cap"],"guest_wall_ms":r["guest_wall_ms"]})
