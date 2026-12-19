"""Read the measured special output and generated-source metadata."""
from decimal import Decimal,localcontext
from hashlib import sha256
import json,math
from pathlib import Path
p=Path(__file__).resolve().parent
b=(p/"evidence.json").read_bytes()
def need(t,s):
    if not t:raise ValueError(s)
need(sha256(b).hexdigest()=="84ad0b8af594756c6050e9d8b3dbdca014160902dfd3e19d33017a2acfdf29fc","changed evidence")
x=json.loads(b); r=x["local_special"]; term=r["result"]
need(r["wasm_sha256"]=="03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652" and
     r["local_decoded_zip_sha256"]=="b5f35e71fbd6c8284a66f80d9abf3e5a5d36a4e1ac8f550e2d36652411c395e1" and
     r["loader_sha256"]=="2bf406022e920be4e1ff72c6e8ae0edfd14808e1cba5fd07499b344ff575c880","runtime pins")
need(r["guest_starts"]==1 and r["site_calls"]==0 and not r["lx_target_zip_used"] and
     term["exit_code"]==0 and not term["stdout_truncated"] and not term["stderr"] and
     term["fuel_used"]==318869220 and term["fuel_used"]<r["fuel_limit"],"numerical terminal scope/limits")
j=json.loads(term["stdout"])
need(j["version"]=="1.18.1" and len(j["observed"])==6,"expected observations")
with localcontext() as c:
    c.prec=50
    em=Decimal(-1).exp()
    expect=[("stdtr",Decimal("0.75")),("stdtrit",Decimal(1)),("fdtr",Decimal("0.5")),
            ("fdtri",Decimal(1)),("chdtr",1-em),("chdtrc",em)]
    err=[]
    for o,(name,t) in zip(j["observed"],expect,strict=True):
        need(o["kernel"]==name and o["native_ufunc"] is True and o["state"]=="computed" and math.isfinite(o["value"]),
             "non-original/incomplete special result")
        v=abs(Decimal(str(o["value"]))-t)
        need(v<Decimal("1e-13"),"analytic mismatch")
        err.append(v)
stages=x["generation"]
names=set()
for stage in stages:
    need(stage["state"]=="generated_uncompiled","compile scope changed")
    for s in stage["steps"]:
        need(s["exit"]==0 and s["expected_initializer"] and s["bytes"]>0 and len(s["sha256"])==64,"Cython observation invalid")
        need(s["file"] not in names,"duplicate generator record")
        names.add(s["file"])
need(names=={"_cyutility.c","_stats.c","_sobol.c","_ansari_swilk_statistics.c","_ni_label.c","_qmc_cy.cpp","_qmvnt_cy.cpp"},
     "unexpected generator coverage")
print(json.dumps({"native_special_points":len(err),"max_decimal_difference":str(max(err)),
 "generated_only":len(names),"guest_starts":0,"site_calls":0},sort_keys=True))
