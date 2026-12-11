import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {researchCall,researchTools} from './research-runner.mjs';
import {l1FailureDiagnostic,l1RunnerCapabilities} from './runner-diagnostics.mjs';
const tools=researchTools.find(t=>t.name==='runner_capabilities');
assert.equal(tools.annotations.readOnlyHint,true);
const catalog=await researchCall({},'runner_capabilities',{});
assert.equal(catalog.default.packages.numpy.version,'2.5.4');
assert.equal(catalog.default.packages.torch.status,'not_bundled');
for(const name of ['accuracy_score','confusion_matrix','f1_score'])assert.ok(catalog.default.packages.sklearn.modules.includes('metrics.'+name));
assert.equal(catalog.automatic_external_execution,false);
const fixture=JSON.parse(readFileSync(new URL('./fixtures/site-wasi/runtime-archive.json',import.meta.url),'utf8'));
const bundled=l1RunnerCapabilities(fixture).default;
for(const entry of ['python','fonts']){
 for(const field of ['compressed_bytes','compressed_sha256','zip_bytes','zip_sha256']){
  assert.equal(bundled.runtime_archive[entry]?.[field],fixture[entry][field],entry+'.'+field);
 }
}
assert.equal(bundled.runtime_archive.sha256,fixture.python.compressed_sha256);
assert.equal(bundled.runtime_archive.compressed_bytes,fixture.python.compressed_bytes);
for(const m of bundled.packages.scipy.modules){
 const root=m.split(/[. ]/)[0];
 assert.ok(!bundled.packages.scipy.not_bundled.includes(root),m+' conflicts with not_bundled');
}
assert.ok(bundled.packages.scipy.modules.some(m=>m.startsWith('spatial.cKDTree')));

assert.equal(l1FailureDiagnostic({error:'site_wasi_interrupted'}).retry_unchanged,null);
assert.equal(l1FailureDiagnostic({result:{stderr:'Traceback\nModuleNotFoundError: missing'}}).category,'missing_dependency');
assert.equal(l1FailureDiagnostic({result:{stderr:'Traceback\nImportError: circular'}}).category,'import_failure');
assert.equal(l1FailureDiagnostic({result:{termination:'fuel_exhausted'}}).retry_unchanged,false);
assert.equal(l1FailureDiagnostic({result:{termination:'runtime_trap'}}).category,'runtime_trap');
assert.equal(l1FailureDiagnostic({result:{stderr:'Traceback\nMemoryError'}}).category,'guest_memory');
console.log('read-only catalog and explicit non-replay failure categories passed');
