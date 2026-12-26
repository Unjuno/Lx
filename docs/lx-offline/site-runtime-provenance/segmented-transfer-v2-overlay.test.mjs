import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync,writeFileSync,mkdirSync,mkdtempSync,rmSync,existsSync,realpathSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {amend,main,spec} from './segmented-transfer-v2-overlay.mjs';
const here=path.dirname(fileURLToPath(import.meta.url));
const source=path.resolve(here,'../../../sites/l1/gpt-sites-runtime/source-v71');
const digest=b=>createHash('sha256').update(b).digest('hex');
test('historical v71 snapshot pinned and three substitutions produce exact current overlay',()=>{
  for (const [name,rule] of Object.entries(spec)) {
    const old=readFileSync(path.join(source,name));
    const next=amend(name,old);
    assert.deepEqual([old.length,digest(old)],rule.old);
    assert.deepEqual([next.length,digest(next)],rule.next);
    let inverse=new TextDecoder().decode(next);
    for (const [before,after] of [...rule.substitutions].reverse()) {
      assert.equal(inverse.indexOf(after),inverse.lastIndexOf(after));
      inverse=inverse.replace(after,before);
    }
    assert.deepEqual(Buffer.from(inverse),old);
  }
});
test('reject changed source, already amended source and unlisted file',()=>{
  for (const name of Object.keys(spec)) {
    const old=readFileSync(path.join(source,name));
    const wrong=Buffer.from(old);wrong[0]^=1;
    assert.throws(()=>amend(name,wrong),/old source pin mismatch/);
    assert.throws(()=>amend(name,amend(name,old)),/old source pin mismatch/);
  }
  assert.throws(()=>amend('other.mjs',Buffer.alloc(0)),/exact named/);
});
test('source-only verifier reports no deployment or scientific admission',()=>{
  const r=main(['verify',source]);
  assert.equal(r.segmentedBytes,2*1024*1024);
  assert.equal(r.chunkBytes,64*1024);
  assert.equal(r.siteDeployment,false);
  assert.equal(r.nativeExecution,false);
  assert.equal(r.formalCaseAdmission,false);
  assert.equal(r.emitted,false);
});

test('exported pins are recursively immutable',()=>{
  assert.ok(Object.isFrozen(spec));
  for (const rule of Object.values(spec)) {
    assert.ok(Object.isFrozen(rule) && Object.isFrozen(rule.old) &&
      Object.isFrozen(rule.next) && Object.isFrozen(rule.substitutions));
    for(const edit of rule.substitutions) assert.ok(Object.isFrozen(edit));
  }
});
test('fresh emit rejects historical descendant and independently reads back exact sibling outputs',()=>{
  const tmp=realpathSync(mkdtempSync(path.join(tmpdir(),'lx-transfer-overlay-test-')));
  try {
    const staged=path.join(tmp,'source');
    mkdirSync(staged);
    for(const name of Object.keys(spec)) writeFileSync(path.join(staged,name),readFileSync(path.join(source,name)));
    const forbidden=path.join(staged,'forbidden-output');
    assert.throws(()=>main(['emit',staged,forbidden]),/outside historical source root/);
    assert.equal(existsSync(forbidden),false);
    const output=path.join(tmp,'output');
    const r=main(['emit',staged,output]);
    assert.equal(r.emitted,true);
    for(const [name,rule] of Object.entries(spec)) {
      const old=readFileSync(path.join(staged,name));
      const next=readFileSync(path.join(output,name));
      assert.deepEqual([old.length,digest(old)],rule.old);
      assert.deepEqual([next.length,digest(next)],rule.next);
    }
  } finally {rmSync(tmp,{recursive:true,force:true});}
});
