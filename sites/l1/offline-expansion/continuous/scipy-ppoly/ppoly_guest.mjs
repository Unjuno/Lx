// One distinct local-only PPoly test, no automatic retry.
import assert from 'node:assert/strict';
import {existsSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';

const [, , runtime, fresh, authorization]=process.argv;
assert.ok(runtime && fresh && authorization==="--explicit-run");
const {run,source,identity:preflight,hash}=await import('./ppoly_preflight.mjs');
const attempt=resolve(fresh,'attempt.json'), terminal=resolve(fresh,'terminal.json');
assert.ok(!existsSync(attempt)&&!existsSync(terminal),'no replay');
const identity={scope:'offline genuine scipy.interpolate.PPoly fixed quadratic; not QuTiP',...preflight,fuel_cap:520000000};
writeFileSync(attempt,JSON.stringify({...identity,invocation_pending_or_started:true})+'\n',{flag:'wx',mode:0o600});
const at=performance.now();
const result=run(source.toString('utf8'),{fuel:identity.fuel_cap});
let failure=null;
try {
 const d=JSON.parse(result.stdout);
 assert.deepEqual(Object.keys(d).sort(),['integral','max_pointwise_error','oracle_checks']);
 assert.equal(d.oracle_checks,25);
 assert.ok(Number.isFinite(d.max_pointwise_error)&&d.max_pointwise_error>=0&&d.max_pointwise_error<=1e-12);
 assert.ok(Number.isFinite(d.integral)&&Math.abs(d.integral-23/3)<=1e-12);
} catch (e) { failure=String(e).slice(0,500); }
const verified=failure===null&&result.exit_code===0&&result.termination===null&&result.stderr===''&&Number.isInteger(result.fuel_used)&&result.fuel_used>0&&result.fuel_used<=identity.fuel_cap;
const record={...identity,verified,guest_calls:1,stop_observed:true,elapsed_ms:Math.round(performance.now()-at),oracle_error:failure,stdout_sha256:hash(result.stdout),...result};
writeFileSync(terminal,JSON.stringify(record)+'\n',{flag:'wx',mode:0o600});
console.log(JSON.stringify(record));
if(!verified) process.exitCode=1;
