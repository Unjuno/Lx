"""Re-derive coverage and verify receipt Git blobs; no guest."""
from collections import Counter
from pathlib import Path
import hashlib,json,re,subprocess
m=json.loads(Path(__file__).with_name("ledger.json").read_text())
def read(rev,path,expected):
    raw=subprocess.check_output(["git","show",f"{rev}:{path}"])
    assert hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==expected,path
    return json.loads(raw)
def norm(s):return re.sub(r"[-_.]+","-",s).lower()
inventory={}
for p,h in m["locked_files"].items():
    for item in read(m["legacy_commit"],p,h):
        n,v=norm(item["name"]),item["version"]
        assert n not in inventory or inventory[n]==v,n
        inventory[n]=v
assert len(inventory)==114 and "pip" not in inventory
assert len(m["rows"])==len(inventory) and {r["name"] for r in m["rows"]}==set(inventory)
def valid(d):
    for p in ("exit_code","result.exit_code","execution.exit_code","result.result.exit_code","out.exit_code"):
        node=d
        for part in p.split("."):node=node.get(part) if isinstance(node,dict) else None
        if type(node) is int:return node==0
    return (d.get("status")=="VERIFIED_USER_SOCP_PRIMAL_DUAL" and d.get("observed_end") is True
            or d.get("status")=="VERIFIED_WITH_TOLERANCE" and d.get("engine_launches")==1)
counts=Counter()
for r in m["rows"]:
    assert r["legacy_version"]==inventory[r["name"]]
    bucket="unverified"
    if "receipt" in r:
        d=read(m["audited_main_commit"],r["receipt"],r["receipt_git_blob_sha1"])
        assert valid(d) and r["scope"] and r["provenance"],r["receipt"]
        bucket="exact_version_wasi" if r["observed"]==r["legacy_version"] else "different_or_substitute"
    assert bucket==r["bucket"],r["name"]
    counts[bucket]+=1
print(json.dumps(dict(main=m["audited_main_commit"],legacy=m["legacy_commit"],total=len(inventory),counts=dict(counts)),sort_keys=True))
