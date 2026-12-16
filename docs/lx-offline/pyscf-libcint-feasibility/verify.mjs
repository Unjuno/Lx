import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {references} from './oracle.mjs';
const rows=readFileSync(process.argv[2],'utf8').trim().split('\n').map(JSON.parse);
assert.equal(rows.length,3);
const maximum={overlap:0,kinetic:0,nuclear:0,electron_repulsion:0};
for(const [i,r] of references.entries()){
 const row=rows[i];assert.ok(Math.abs(row.bond_bohr-r.R)<1e-13);assert.equal(row.terms.length,28);
 for(const [k,v] of row.terms.entries()){
  const key=k>=12?'electron_repulsion':['overlap','kinetic','nuclear'][k%3];
  assert.ok(Number.isFinite(v));
  maximum[key]=Math.max(maximum[key],Math.abs(v-r.terms[k]));
 }
}
assert.ok(Object.values(maximum).every(x=>x<=2e-10),JSON.stringify(maximum));
console.log(JSON.stringify({terms_compared:84,maximum}));
