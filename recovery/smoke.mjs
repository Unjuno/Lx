import assert from 'node:assert/strict';
import fs from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {createWasiRunner} from '../dist/server/wasi/site-wasi-runtime.mjs';
const get = name => fs.readFileSync(new URL('../dist/server/wasi/'+name,import.meta.url));
const fit = createWasiRunner(new WebAssembly.Module(get('python315-metered.wasm')),gunzipSync(get('stdlib.bin')));
const r = fit(`
import numpy as np
from transforms3d.axangles import axangle2mat
from array_api_compat import array_namespace
v=axangle2mat([0,0,1], np.pi/2) @ np.array([1.,0.,0.])
assert np.allclose(v,[0,1,0],atol=1e-12)
assert abs(float(array_namespace(v).linalg.vector_norm(v))-1)<1e-12
print('PASS: L1 v38 rotation and norm')
`);
assert.equal(r.exit_code, 0, JSON.stringify(r));
console.log(r.stdout.trim());
