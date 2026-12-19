/** Contract tests of the public dispatcher, not evidence of real WASI behavior. */
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {exercise} from './suite.mjs';

function simulatedGuest(transform=(x)=>x) {
  let index=0;
  return (code,opts)=>{
    const i=index++;
    assert.equal(opts.fuel,650_000_000);
    if (i===0) {
      assert.equal(Buffer.from(opts.datasetBytes).toString(),'42');
      assert.equal(opts.workspaceFiles,undefined);
      assert.match(code,/selected dataset bytes differ/);
    } else {
      assert.equal(opts.datasetBytes,undefined);
      assert.deepEqual(opts.workspaceFiles.map(x=>x.name),['base-files-ci.py','base-files-note.txt']);
      assert.equal(opts.workspaceFiles[1].content,'own input\n');
    }
    return transform({language:'site-wasi-python',runtime:'site_worker',python_version:'3.15.2',
      stdout:i===0?'selected input: 42; unchanged and read-only\n':'selected workspace: own input; previous dataset absent\n',
      stderr:'',exit_code:0,termination:null,fuel_used:1},i);
  };
}

test('real public dispatcher supplies selected input and workspace to two separate test callbacks',async()=>{
  const report=await exercise(simulatedGuest());
  assert.equal(report.cases.length,2);
  assert.equal(report.callbacks,2);
});
test('the gate will not certify a writable input or a missing workspace observation',async()=>{
  await assert.rejects(exercise(simulatedGuest((r,i)=>i===0?{...r,stdout:'changed input\n'}:r)),/guest observable differs/);
  await assert.rejects(exercise(simulatedGuest((r,i)=>i===1?{...r,stdout:'workspace missing\n'}:r)),/guest observable differs/);
});
test('the gate does not accept a stopped failed job or an unmetered output as success',async()=>{
  await assert.rejects(exercise(simulatedGuest((r,i)=>i===0?{...r,exit_code:1,stderr:'unexpected failure'}:r)),/did not finish successfully/);
  await assert.rejects(exercise(simulatedGuest((r,i)=>i===0?{...r,fuel_used:0}:r)),/not a bounded metered result/);
});
