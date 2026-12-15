"""Reference uses literal byte encoding and integer sums; no fsspec import."""
import hashlib,json,sys
expected=dict(tile=[-2,3,7,11,-5,13],cross=[7,11,-5],row=[11,-5,13],count=6,total=27,
              row_total=19,mean_ratio=[27,6],eof=True,
              rejected=["negative","empty","unaligned","past_end","boolean","missing_file"],
              sha256=hashlib.sha256(bytes.fromhex("feffffff 03000000 07000000 0b000000 fbffffff 0d000000")).hexdigest())
if len(sys.argv)>1:
    data=json.load(open(sys.argv[1]))
    if "stdout" in data:
        raw=data["stdout"].encode()
        assert data["exit_code"]==0 and data["stop_observed"] and data["guest_calls"]==1 and not data["stderr"] and data["termination"] is None
        assert len(raw)==data["stdout_bytes"] and hashlib.sha256(raw).hexdigest()==data["stdout_sha256"]
        data=json.loads(raw)
    assert data==expected
print(json.dumps(expected,sort_keys=True))
