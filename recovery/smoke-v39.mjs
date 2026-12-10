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
from scipy.signal import windows
h=windows.hann(5)
assert len(windows.__all__)==9 and np.allclose(h,[0,.5,1,.5,0])
assert np.allclose(np.abs(np.fft.rfft(h)),[2,1.30901699437,.1909830056])
print('PASS: L1 v39 rotation, norm and SciPy windows')
`);
assert.equal(r.exit_code, 0, JSON.stringify(r));
console.log(r.stdout.trim());
