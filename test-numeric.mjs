import assert from 'node:assert/strict';
import {runNumeric} from './numeric.mjs';
let z=runNumeric({code:'let h = scale(x, 2); let y = add(h, x); return dot(y, y);',inputs:{x:[1,2,3]}});
assert.deepEqual(z,{value:126,operations:3});
assert.deepEqual(runNumeric({code:'return matvec(m, x);',inputs:{m:[[1,2],[3,4]],x:[1,2]}}).value,[5,11]);
assert.deepEqual(runNumeric({code:'return norm(x);',inputs:{x:[3,4]}}).value,5);
for(const code of ['return window;','return fetch(x);','return x.constructor;', 'while (1) {}','return div(1,0);','return dot(x,1);','return add(x,x) trailing','let x=1; return x;','return 1e1000;']){
 assert.throws(()=>runNumeric({code,inputs:{x:[1,2]}}),undefined,code);
}
console.log('Residual, matrix/vector, norm, syntax rejection, shape and overflow tests passed');
