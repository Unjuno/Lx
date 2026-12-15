import assert from 'node:assert/strict';
import {existsSync,readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';

const [, , runtime, fresh, authorization] = process.argv;
assert.ok(runtime && fresh && authorization==='--explicit-run');
const {run,identity:profile,hash}=await import('../ppoly_preflight.mjs');
const local=(name)=>readFileSync(new URL(name,import.meta.url));
const src=local('probe.py'), zip=local('project.zip');
assert.equal(hash(src),'a6405cf4f06067b4aafa0ca1fbe2dba9d460ba3da63abcb12a83c196ade3bba3');
assert.equal(hash(zip),'ff1729120496ed7ae2c1bed7ea45a71993b9069b7bb4f04bc30691100ad0b624');
assert.equal(zip.length,52901);
const attempt=resolve(fresh,'attempt.json'), terminal=resolve(fresh,'terminal.json');
assert.ok(!existsSync(attempt)&&!existsSync(terminal),'no replay');
const {fixture_sha256:unused,...pins}=profile;
const identity={scope:'offline genuine QuTiP 5.2.0 exact release prefix, next import boundary only',...pins,source_sha256:hash(src),project_sha256:hash(zip),fuel_cap:520000000};
writeFileSync(attempt,JSON.stringify({...identity,invocation_pending_or_started:true})+'\n',{flag:'wx',mode:0o600});
const start=performance.now();
const out=run(src.toString('utf8'),{fuel:identity.fuel_cap,projectFiles:[{name:'project.zip',data:zip}]});
let observed=null, failure=null;
try {
 observed=JSON.parse(out.stdout);
 assert.equal(observed.status,'import_blocked');
 assert.equal(observed.qutip_version,'5.2.0');
 assert.equal(observed.public_qobj_executed,false);
 assert.deepEqual(observed.scipy_origins,{PPoly:'scipy.interpolate._interpolate',BSpline:'scipy.interpolate._bsplines',make_interp_spline:'scipy.interpolate._bsplines'});
 assert.deepEqual(observed.frames,[['qutip/__init__.py',33],['qutip/core/__init__.py',2],['qutip/core/coefficient.py',27],['qutip/core/data/__init__.py',3]]);
 assert.ok(['ImportError','ModuleNotFoundError'].includes(observed.error));
 assert.ok(/qutip\.core\.data/.test(observed.name)&&/\bdense\b/.test(observed.message));
} catch (err) { failure=String(err).slice(0,500); }
const verified=failure===null&&out.exit_code===0&&out.termination===null&&out.stderr===''&&Number.isInteger(out.fuel_used)&&out.fuel_used>0&&out.fuel_used<=identity.fuel_cap;
const receipt={...identity,verified_expected_blocker:verified,package_pass:false,public_qobj_executed:false,guest_calls:1,stop_observed:true,elapsed_ms:Math.round(performance.now()-start),oracle_error:failure,stdout_sha256:hash(out.stdout),...out};
writeFileSync(terminal,JSON.stringify(receipt)+'\n',{flag:'wx',mode:0o600});
console.log(JSON.stringify(receipt));
if(!verified) process.exitCode=1;
