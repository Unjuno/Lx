import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,writeFileSync,rmSync,linkSync,symlinkSync,readFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {verifyRecoveryInputs,validateContract} from '../scripts/check-native-recovery-inputs.mjs';
const sha=x=>createHash('sha256').update(x).digest('hex');
const roles=[['common-000',0,0,'first'],['common-002',2,2,'second']].map(([id,h5Ordinal,pymcOrdinal,text])=>
  ({id,h5Ordinal,pymcOrdinal,bytes:Buffer.byteLength(text),sha256:sha(text),historicalEvidence:'historically-measured-pin-now-matched'}));
const contract={schema:'lx.common-native-recovery-contract/v1',roles,
  coverage:{sharedExactRoles:2,sharedExactBytes:roles.reduce((sum,x)=>sum+x.bytes,0)},
  blockedHistoricalSolverArchives:['arpack','spropack','dpropack','cpropack','zpropack'].map(id=>({id,
    historicalExpectedBytes:1,historicalExpectedSha256:'a'.repeat(64),status:'historical-raw-not-recovered'})),
  gates:{historicalSolverArchiveIdentity:false,strictLinkReady:false,originalScienceVerified:false,siteReady:false,distributionAuthorized:false}};
const officialContract=JSON.parse(readFileSync(new URL('../recovery/common-runtime-contract.json',import.meta.url),'utf8'));
test('checked contract has exact shared coverage and explicit unavailable solver roles',()=>{
  assert.equal(validateContract(officialContract).size,447);
  assert.equal(officialContract.coverage.sharedExactBytes,142831181);
  assert.equal(officialContract.coverage.h5py.currentRawMatched,477);
  assert.equal(officialContract.coverage.pymc.currentRawMatched,604);
  assert.equal(officialContract.blockedHistoricalSolverArchives.length,5);
  assert.equal(officialContract.gates.strictLinkReady,false);
  assert.equal(officialContract.roles.filter(r=>r.historicalEvidence==='expected-pin-now-measured').length,3);
});
function fixture(t){
  const root=mkdtempSync(join(tmpdir(),'lx-recovery-test-'));
  t.after(()=>rmSync(root,{recursive:true,force:true}));
  const manifest=rows=>writeFileSync(join(root,'inputs.json'),JSON.stringify({schema:'lx.native-recovery-inputs/v1',roles:rows}));
  writeFileSync(join(root,'first.o'),'first');writeFileSync(join(root,'second.o'),'second');
  manifest([{id:'common-000',file:'first.o'},{id:'common-002',file:'second.o'}]);
  const run=()=>verifyRecoveryInputs({contract,inputRoot:root,manifestRelative:'inputs.json'});
  return {root,manifest,run};
}
test('exact locally supplied inputs verify only shared identity, not runtime/link/Site',t=>{
  const f=fixture(t),r=f.run();
  assert.equal(r.status,'VERIFIED_SHARED_INPUTS');assert.equal(r.sharedInputIdentityVerified,true);
  assert.equal(r.verifiedRoles,2);assert.equal(r.verifiedBytes,11);
  for(const k of ['historicalSolverArchiveIdentity','strictLinkReady','originalScienceVerified','siteReady','distributionAuthorized'])assert.equal(r[k],false);
  assert.ok(!JSON.stringify(r).includes(f.root));
});
test('incomplete role list does not authorize anything',t=>{
  const f=fixture(t);f.manifest([{id:'common-000',file:'first.o'}]);
  const r=f.run();assert.equal(r.status,'INCOMPLETE');assert.deepEqual(r.missingRoleIds,['common-002']);
  assert.equal(r.sharedInputIdentityVerified,false);assert.equal(r.siteReady,false);
});
test('a same-size wrong SHA is rejected',t=>{
  const f=fixture(t);writeFileSync(join(f.root,'first.o'),'wrong');
  const r=f.run();assert.equal(r.status,'REJECTED');assert.deepEqual(r.rejected,[{id:'common-000',reason:'sha256_mismatch'}]);
});
test('oversize and unreadable leaf reject without revealing local names',t=>{
  const f=fixture(t);writeFileSync(join(f.root,'first.o'),'too long');rmSync(join(f.root,'second.o'));
  const r=f.run();assert.equal(r.status,'REJECTED');assert.equal(r.rejected.length,2);
  assert.ok(!JSON.stringify(r).includes(f.root));
});
test('unknown role, duplicate role and duplicate file fail closed',t=>{
  const f=fixture(t);
  for(const rows of [
    [{id:'common-999',file:'first.o'}],
    [{id:'common-000',file:'first.o'},{id:'common-000',file:'second.o'}],
    [{id:'common-000',file:'first.o'},{id:'common-002',file:'first.o'}]
  ]){f.manifest(rows);assert.throws(f.run,/invalid_or_duplicate_manifest_role/);}
});
test('traversal, absolute, backslash and manifest-as-operand reject',t=>{
  const f=fixture(t);
  for(const file of ['../first.o','/tmp/first.o','x\\first.o','inputs.json']){
    f.manifest([{id:'common-000',file}]);assert.throws(f.run,/invalid_or_duplicate_manifest_role/);
  }
});
test('symlink and hardlink operands reject',t=>{
  const f=fixture(t);
  symlinkSync('first.o',join(f.root,'sym.o'));
  f.manifest([{id:'common-000',file:'sym.o'}]);
  assert.equal(f.run().status,'REJECTED');
  linkSync(join(f.root,'first.o'),join(f.root,'hard.o'));
  f.manifest([{id:'common-000',file:'hard.o'}]);
  assert.equal(f.run().status,'REJECTED');
});
test('a contract cannot silently promote any readiness gate',()=>{
  assert.throws(()=>validateContract({...contract,gates:{...contract.gates,siteReady:true}}),/invalid_contract_gates/);
});
