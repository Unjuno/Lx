import hashlib,json,sys
from pathlib import Path
expected={"table":("+---------------------------+\n"
"| sensor | n |  mean | span |\n"
"|--------+---+-------+------|\n"
"| r2/β   | 3 | -4.00 |   10 |\n"
"| r1/α   | 3 | +7.00 |    8 |\n"
"+---------------------------+\n"),
"versions":{"rich":"15.0.0","pygments":"2.21.0","markdown-it-py":"4.3.0","mdurl":"0.1.2"}}
def verify(r):
    assert r==expected and "\x1b" not in r["table"]
if len(sys.argv)>1:
    data=json.loads(Path(sys.argv[1]).read_bytes())
    if "stdout" in data:
        raw=data["stdout"].encode()
        assert data["exit_code"]==0 and data["guest_calls"]==1 and data["stop_observed"] and not data["stderr"] and data["termination"] is None
        assert len(raw)==data["stdout_bytes"] and hashlib.sha256(raw).hexdigest()==data["stdout_sha256"]
        data=json.loads(raw)
    verify(data)
for field,alteration in [("r2/β","r9/β"),("-4.00","+4.00"),("+7.00","+7.0"),("| sensor","\x1b[0m| sensor")]:
    try:verify(dict(expected,table=expected["table"].replace(field,alteration)))
    except AssertionError:pass
    else:raise AssertionError(field)
print(json.dumps(expected,sort_keys=True))
