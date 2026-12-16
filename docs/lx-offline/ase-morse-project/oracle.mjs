// Independent Morse energy, quintic cutoff and radial finite differences.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const raw=readFileSync("model.json"), m=JSON.parse(raw), k=m.rho0/m.r0_A;
const lo=m.r0_A*1.9,hi=m.r0_A*2.7;
function e(r){
 const x=Math.exp(-k*(r-m.r0_A)), y=Math.min(1,Math.max(0,(r-lo)/(hi-lo)));
 return m.epsilon_eV*((1-x)*(1-x)-1)*(1-10*y**3+15*y**4-6*y**5);
}
const de=(r,h)=>(e(r+h)-e(r-h))/(2*h);
const want=m.distances_A.map(r=>({r_A:r,energy_eV:e(r),force_eV_per_A:de(r,.00001)}));
assert.ok(want.every(x=>Math.abs(x.force_eV_per_A-de(x.r_A,.000005))<1e-8));
const points=m.distances_A.slice(0,3);
assert.equal(points[1],m.r0_A);const h=points[1]-points[0];
const curvature=r=>(e(r+h)+e(r-h)-2*e(r))/(h*h);
const exact=2*m.epsilon_eV*k*k;
assert.ok(Math.abs(curvature(m.r0_A)-exact)<.001);
assert.ok(want[0].force_eV_per_A<0&&want[2].force_eV_per_A>0&&want[4].force_eV_per_A>0);
assert.equal(Math.abs(want[5].energy_eV),0);assert.equal(want[5].force_eV_per_A,0);
if(process.argv[2]){
 const z=JSON.parse(readFileSync(process.argv[2],"utf8"));assert.equal(z.schema,"lx-ase-morse-result-v1");assert.equal(z.ase,"3.25.0");
 assert.equal(z.model_sha256,createHash("sha256").update(raw).digest("hex"));assert.equal(z.results.length,want.length);
 for(let i=0;i<want.length;i++){
   const x=z.results[i],y=want[i];assert.equal(x.r_A,y.r_A);assert.ok(Math.abs(x.energy_eV-y.energy_eV)<1e-11);
   assert.equal(x.forces_eV_per_A.length,2);
   for(let j=0;j<2;j++){
     assert.equal(x.forces_eV_per_A[j].length,3);assert.ok(Math.abs(x.forces_eV_per_A[j][0]-(j?-1:1)*y.force_eV_per_A)<1e-8);
     assert.ok(x.forces_eV_per_A[j].slice(1).every(f=>Math.abs(f)<1e-12));
   }
 }
 const a=z.results;
 assert.ok(Math.abs((a[0].energy_eV+a[2].energy_eV-2*a[1].energy_eV)/(h*h)-exact)<.001);
}
console.log(JSON.stringify({want,exact_curvature_eV_per_A2:exact,fd_curvature_eV_per_A2:curvature(m.r0_A)}));
