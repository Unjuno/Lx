import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {verifyDaskFixed} from './verify_dask_fixed.mjs';

const want={case:'dask',chunks:13,dask:'2025.5.1',numpy:'2.5.4',
  platform:'wasi',records:100_000,sum:4_999_950_000};
const prior=JSON.parse(readFileSync(new URL('../../legacy-dask-sync/dask-r2-a.terminal.json',import.meta.url)));
const raw=prior.stdout;

test('published capture uses the exact independent fixed sum and version contract',()=>{
  assert.equal(createHash('sha256').update(raw).digest('hex'),
    '21ffb31898eccc4c9c2ea8e3dea54303e2e036de357a01b19f9fd59fe762020b');
  assert.deepEqual(verifyDaskFixed(raw),want);
});
test('wrong total, count, tail chunk and a numerically equivalent float spelling do not pass',()=>{
  for(const altered of [
    raw.replace('4999950000','4999950001'),
    raw.replace('100000','99999'),
    raw.replace('"chunks": 13','"chunks": 12'),
    raw.replace('4999950000','4999950000.0'),
  ]) assert.throws(()=>verifyDaskFixed(altered),/fixed Dask/);
});
test('native/platform, Dask/NumPy version substitution and malformed record do not pass',()=>{
  for(const altered of [
    raw.replace('"wasi"','"linux"'),
    raw.replace('2025.5.1','2025.5.2'),
    raw.replace('2.5.4','2.2.6'),
    raw.slice(0,-1),
    raw.replace('"sum":','"sum": 4999950000, "sum":'),
    raw.replace('"case":','"ignored": null, "case":'),
    '{\n',
  ]) assert.throws(()=>verifyDaskFixed(altered),/fixed Dask/);
});
