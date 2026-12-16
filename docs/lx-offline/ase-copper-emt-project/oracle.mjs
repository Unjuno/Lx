// Independent monoatomic FCC EMT lattice sum; no ASE or SciPy imports.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';

const BOHR=0.5291772105638411,BETA=1.809;
const [e0,s0,v0,eta,kappa,lambda]=[-3.51,2.67*BOHR,2.476,1.652/BOHR,2.740/BOHR,1.906/BOHR];
// Default global cutoff is based on the largest Wigner-Seitz radius (Au).
const first=BETA*3.01*BOHR, rc=first*(Math.sqrt(3)+2)/2, cut=rc+.5;
const acu=Math.log(9999)/(2*first-rc);
const smooth=r=>1/(1+Math.exp(acu*(r-rc)));
const base=BETA*s0;
const moments=(r,n)=>[n*smooth(r)*Math.exp(-eta*(r-base)),n*smooth(r)*Math.exp(-kappa*(r/BETA-s0))];
const norm=[12,6,24].map((n,i)=>moments(base*Math.sqrt(i+1),n)).reduce(([x,y],[u,v])=>[x+u,y+v],[0,0]);
function lattice(a) {
  let x=0,y=0,count=0,gap=Infinity;
  // Cartesian half-cell lattice coordinates; integer triples with even parity are FCC.
  for(let i=-4;i<=4;i++)for(let j=-4;j<=4;j++)for(let k=-4;k<=4;k++){
    if((i+j+k)%2 || !(i||j||k))continue;
    const r=a/2*Math.hypot(i,j,k);gap=Math.min(gap,Math.abs(r-cut));
    if(r>=cut)continue;
    let [u,v]=moments(r,1);x+=u;y+=v;count++;
  }
  const ds=-Math.log(x/norm[0])/(BETA*eta);
  return {energy_eV:e0*((1+lambda*ds)*Math.exp(-lambda*ds)-1)+6*v0*(Math.exp(-kappa*ds)-y/norm[1]),count,gap};
}
const raw=readFileSync('model.json'), m=JSON.parse(raw);
const result=m.lattice_A.map(a=>{
  const e=lattice(a), v=a**3/4, h=a/2;
  // For isotropic strain e, dE/de = V*tr(stress); FCC has equal diagonals.
  const grad=d=>(lattice(a*(1+d)).energy_eV-lattice(a*(1-d)).energy_eV)/(6*d*v);
  const s=grad(1e-5), check=grad(5e-6);
  assert.ok(e.gap>.005&&Math.abs(s-check)<1e-8&&e.count>=42);
  return {a_A:a,energy_eV:e.energy_eV,force_eV_per_A:[0,0,0],stress_eV_per_A3:[s,s,s,0,0,0],volume_A3:v,
    structure:{numbers:[29],positions:[[0,0,0]],cell:[[0,h,h],[h,0,h],[h,h,0]],pbc:[true,true,true]},
    neighbors:e.count,cutoff_margin_A:e.gap,stress_fd_disagreement_eV_per_A3:Math.abs(s-check)};
});
if(process.argv[2]) {
 const got=JSON.parse(readFileSync(process.argv[2],'utf8'));
 assert.equal(got.schema,'lx-ase-cu-emt-result-v1');assert.equal(got.ase,'3.25.0');
 assert.equal(got.model_sha256,createHash('sha256').update(raw).digest('hex'));assert.equal(got.results.length,result.length);
 for(let i=0;i<result.length;i++){
  const a=got.results[i], b=result[i];
  assert.equal(a.a_A,b.a_A); assert.deepEqual(a.structure,b.structure);
  for(let [key,tol] of [['energy_eV',1e-11],['volume_A3',1e-11],['force_eV_per_A',1e-10],['stress_eV_per_A3',1e-8]]){
    let x=[a[key]].flat(),y=[b[key]].flat(); assert.equal(x.length,y.length);
    x.forEach((v,j)=>assert.ok(Number.isFinite(v)&&Math.abs(v-y[j])<tol,key));
  }
 }
}
console.log(JSON.stringify(result));
