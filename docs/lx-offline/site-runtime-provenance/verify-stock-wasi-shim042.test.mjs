import test from 'node:test';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { readFixture, verifyFixture } from './verify-stock-wasi-shim042.mjs';

test('pinned browser_wasi_shim stock runtime, link only and three red controls', async (t) => {
  const root = fileURLToPath(new URL('../../../fixtures/site-wasi/shim',import.meta.url));
  const source = readFixture(root);
  await t.test('stock fixture authentic and linkable', async () => {
    const actual=await verifyFixture(source);
    assert.deepEqual(actual,{
      version:'0.4.2',files:11,jsFiles:8,jsBytes:42896,selectedBytes:56649,
      stockStaticEdges:14,requiredBindings:['WASI','File','OpenFile','ConsoleStdout','PreopenDirectory','Directory'],
      allLinked:true,evaluation:0,guest:0
    });
  });
  await t.test('missing index is rejected', async ()=>{
    const altered=new Map(source); altered.delete('dist/index.js');
    await assert.rejects(verifyFixture(altered),/selected file roster mismatch/);
  });
  await t.test('wrong bytes are rejected before module parsing', async ()=>{
    const altered=new Map(source);
    const wrong=Buffer.from(altered.get('dist/wasi.js')); wrong[0]^=1;
    altered.set('dist/wasi.js',wrong);
    await assert.rejects(verifyFixture(altered),/size\/SHA mismatch: dist\/wasi.js/);
  });
  await t.test('unexpected extra member is rejected', async ()=>{
    const altered=new Map(source); altered.set('dist/extra.js',Buffer.from(''));
    await assert.rejects(verifyFixture(altered),/selected file roster mismatch/);
  });
});
