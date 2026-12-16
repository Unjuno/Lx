import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const oracle=(p)=>{
 const d=p[1].map((v,i)=>v-p[0][i]),r=Math.hypot(...d),sigma=3.4,eps=.0103,rc=10.2;
 const u=x=>4*eps*((sigma/x)**12-(sigma/x)**6-(sigma/rc)**12+(sigma/rc)**6);
 const k=(sigma/r)**6,F=d.map(v=>24*eps*(k-2*k*k)*v/(r*r));
 const h=1e-5;
 const check=d.map((v,k)=>(u(Math.hypot(...d.map((x,j)=>x+(j===k?h:0))))-u(Math.hypot(...d.map((x,j)=>x-(j===k?h:0)))))/(2*h));
 return {energy_eV:u(r),forces_eV_per_A:[F,F.map(x=>-x)],structure:{numbers:[18,18],positions:p,cell:[[20,0,0],[0,20,0],[0,0,20]],pbc:[false,false,false]},fd_error:Math.max(...F.map((v,i)=>Math.abs(v-check[i])))};
};
const raw=readFileSync('model.json');
const want=JSON.parse(raw).cases.map(x=>oracle(x.positions));
assert.ok(want.every(x=>x.fd_error<2e-10));
if(process.argv[2]){
 const actual=JSON.parse(readFileSync(process.argv[2]));
 assert.equal(actual.model_sha256,createHash('sha256').update(raw).digest('hex'));
 assert.equal(actual.calculator,'ase.calculators.lj');
 assert.equal(actual.ase,'3.25.0');
 assert.equal(actual.results.length,want.length);
 for(const [i,a] of actual.results.entries()){
  const b=want[i];
  assert.deepEqual(a.structure,b.structure);
  assert.ok(Math.abs(a.energy_eV-b.energy_eV)<1e-11);
  assert.equal(a.forces_eV_per_A.length,2);
  for(const [j,row] of a.forces_eV_per_A.entries()){
   assert.equal(row.length,3);
   row.forEach((x,k)=>assert.ok(Math.abs(x-b.forces_eV_per_A[j][k])<1e-10));
  }
 }
}
console.log(JSON.stringify({status:process.argv[2]?'ase_result_verified':'independent_oracle_only',want}));
