import hashlib,json,subprocess,sys
from pathlib import Path
p=Path(__file__).resolve().parent
a=json.loads((p/'started.json').read_bytes())
t=json.loads((p/'terminal.json').read_bytes())
assert a.pop('state')=='pending_or_started' and all(t[k]==v for k,v in a.items())
assert t['exit_code']==0 and t['stop_observed'] and t['guest_calls']==1 and t['hosted'] is False and t['stderr']=='' and t['termination'] is None
assert t['fuel_used']==1387 and t['fuel_cap']==2000000 and t['memory_cap_mib']==16
for n,key in [('predict.cc','source'),('oracle.py','verifier'),('run.mjs','runner')]:
 assert hashlib.sha256((p/n).read_bytes()).hexdigest()==t[key+'_sha256']
raw=t['stdout'].encode()
assert len(raw)==t['stdout_bytes']==175 and hashlib.sha256(raw).hexdigest()==t['stdout_sha256']
assert json.loads(raw)==json.loads(subprocess.check_output([sys.executable,'-IB',str(p/'oracle.py')]))
b=json.loads((p/'body-audit.json').read_bytes());d=json.loads((p/'admission.json').read_bytes())
assert (b['original_functions'],b['verified_loop_sites'],b['verified_call_sites'])==(73,98,171)
assert b['body_unchanged_except_verified_charges'] and d['admitted'] and not d['guest_started'] and d['metered_sha256']==t['wasm_sha256']
print('PASS: 8 contributions, 4 bases and 4 reconstructed predictions')
