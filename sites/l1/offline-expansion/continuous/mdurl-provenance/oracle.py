import hashlib,json,sys
from pathlib import Path
# UTF-8 β = CE B2; 温度 = E6 B8 A9 E5 BA A6.
prefix="https://archive.example"
path='/data/β%20set/"A".csv'
query="?run=r2&note=%2F"
encoded=prefix+"/data/%CE%B2%20set/%22A%22.csv"+query+"#%E6%B8%A9%E5%BA%A6"
want={"version":"0.1.2","parts":{"protocol":"https:","slashes":True,"auth":None,"port":None,
      "hostname":"archive.example","hash":"#温度","search":query,"pathname":path},
      "answer":{"raw_roundtrip":prefix+path+query+"#温度","encoded":encoded,"encoded_roundtrip":encoded,
       "decoded_path":'/data/β set/"A".csv',"protected_query":query,"query_component":"/","fragment":"#温度"}}
def verify(r):assert r==want
if len(sys.argv)>1:
    got=json.loads(Path(sys.argv[1]).read_bytes())
    if "stdout" in got:
        b=got["stdout"].encode()
        assert got["guest_calls"]==1 and got["stop_observed"] and got["exit_code"]==0 and not got["stderr"] and got["termination"] is None
        assert hashlib.sha256(b).hexdigest()==got["stdout_sha256"] and len(b)==got["stdout_bytes"]
        got=json.loads(b)
    verify(got)
for key,v in [("encoded",encoded.replace("%20","%2520")),("fragment","#temperature"),("protected_query","?run=r2&note=/")]:
    try:verify(dict(want,answer=dict(want["answer"],**{key:v})))
    except AssertionError:pass
    else:raise AssertionError(key)
print("PASS: exact URI decomposition; UTF-8, quoting, reserved query, round trips; three mutated outputs rejected")
