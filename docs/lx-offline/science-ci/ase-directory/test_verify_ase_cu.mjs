import assert from 'node:assert/strict';
import {test} from 'node:test';
import {reference,verifyAseCu} from './verify_ase_cu.mjs';

// Historical scalar values used as a unit vector, never a replacement for fresh WASI.
const data='{"atoms":4,"energy_ev":-0.02675507,"max_force_ev_a":0.0,"mic_a":2.54558441,"pbc":[true,true,true],"volume_a3":46.656}';
test('separate FCC lattice sum and complete original shape',()=>{
 assert(Math.abs(reference().energy_ev-(-0.0267550747432))<1e-10);
 assert.equal(verifyAseCu(data).atoms,4);
});
for(const [label,s] of [
 ['wrong atom count', data.replace('"atoms":4','"atoms":1')],
 ['wrong FCC volume', data.replace('46.656','11.664')],
 ['wrong MIC', data.replace('2.54558441','2.65165043')],
 ['wrong EMT energy', data.replace('-0.02675507','-0.02675500')],
 ['lost periodicity', data.replace('[true,true,true]','[true,false,true]')],
 ['non-zero force', data.replace('0.0,','0.000001,')],
 ['duplicate key', data.replace('{"atoms":4','{"atoms":4,"atoms":4')],
 ['extra trailing bytes',data+'\n'],
 ['extra carriage return',data+'\r'],
]) test('independent result checker rejects '+label,()=>assert.throws(()=>verifyAseCu(s)));
