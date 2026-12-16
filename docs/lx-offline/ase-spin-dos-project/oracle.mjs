// Analytic mixture moments and direct sampled Gaussian sums (no ASE/SciPy).
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const raw=readFileSync("model.json"), m=JSON.parse(raw), w=m.width_eV;
const energies=m.sample_indices.map(i=>-5+i*10/1024);
const rows=m.levels_eV.map((spin,s)=>{
 const terms=spin.flatMap((k,i)=>k.map(x=>[m.weights[i],x-m.fermi_eV[s]]));
 const mom=fn=>terms.reduce((v,[a,u])=>v+a*fn(u),0);
 return {moments:[mom(()=>1),mom(u=>u),mom(u=>u*u+w*w/2)],
   samples:energies.map(e=>mom(u=>Math.exp(-(((e-u)/w)**2))/(Math.sqrt(Math.PI)*w)))};
});
rows.push(Object.fromEntries(["moments","samples"].map(k=>[k,rows[0][k].map((x,i)=>x+rows[1][k][i])])));
assert.ok(Math.abs(rows[0].moments[1]+.05)<1e-15&&Math.abs(rows[1].moments[1]-.175)<1e-15);
assert.equal(rows[2].moments[0],4);
if(process.argv[2]){
 const a=JSON.parse(readFileSync(process.argv[2],"utf8"));
 assert.equal(a.schema,"lx-ase-spin-dos-result-v1");assert.equal(a.ase,"3.25.0");
 assert.equal(a.model_sha256,createHash("sha256").update(raw).digest("hex"));
 assert.equal(a.points,1025);assert.deepEqual(a.sample_indices,m.sample_indices);
 assert.deepEqual(a.sample_eV,energies);
 assert.ok(Number.isFinite(a.spin_sum_max_abs)&&a.spin_sum_max_abs<2e-14);
 assert.equal(a.rows.length,3);
 for(let i=0;i<3;i++) for(const k of ["moments","samples"]){
   const x=a.rows[i][k],y=rows[i][k];assert.equal(x.length,y.length);
   x.forEach((v,j)=>assert.ok(Number.isFinite(v)&&Math.abs(v-y[j])<2e-11,JSON.stringify({i,k,j,v,expected:y[j]})));
 }
}
console.log(JSON.stringify({energies,rows}));
