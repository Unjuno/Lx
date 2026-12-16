// Independent monoatomic FCC EMT lattice sum with affine simple shear; no ASE or SciPy imports.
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
const raw=readFileSync("model.json"),m=JSON.parse(raw),a=m.lattice_A,V=a**3/4,h=a/2;
function energy(a,g,n){
 let x=0,y=0,gap=Infinity,count=0;
 for(let i=-n;i<=n;i++)for(let j=-n;j<=n;j++)for(let k=-n;k<=n;k++){
   if((i+j+k)%2 || !(i||j||k))continue;
   const r=a/2*Math.hypot(i+g*j,j,k); gap=Math.min(gap,Math.abs(r-cut));
   if(r>=cut)continue;
   let [u,v]=moments(r,1);x+=u;y+=v;count++;
 }
 const ds=-Math.log(x/norm[0])/(BETA*eta);
 return {e:e0*((1+lambda*ds)*Math.exp(-lambda*ds)-1)+6*v0*(Math.exp(-kappa*ds)-y/norm[1]),gap,count};
}
const E=(a,g)=>energy(a,g,4).e;
const ds=(f,g,d)=>(f(g+d)-f(g-d))/(2*d);
const pres=ds(g=>E(a*(1+g),0),0,1e-5)/(3*V);
assert.ok(Math.abs(pres)<1e-8,'base isotropic stress');
const [coarse,fine]=m.strain_steps;
const result=[0,-coarse,coarse,-fine,fine].map(g=>{
 const w=energy(a,g,4),v=energy(a,g,6);
 assert.equal(w.count,v.count); assert.ok(w.gap>.05&&Math.abs(w.e-v.e)<1e-12);
 const stress=d=>ds(t=>E(a,t),g,d)/V;
 assert.ok(Math.abs(stress(1e-5)-stress(5e-6))<1e-9);
 return {strain:g,volume_A3:V,cell:[[g*h,h,h],[h,0,h],[h+g*h,h,0]],energy_eV:w.e,
         stress_xy_eV_per_A3:stress(1e-5),neighbors:w.count,cutoff_margin_A:w.gap};
});
function fit(rows,stress){
 const e=rows.map(x=>x.energy_eV),s=rows.map(stress);
 const Cenergy=[(e[1]+e[2]-2*e[0])/(V*coarse**2),(e[3]+e[4]-2*e[0])/(V*fine**2)];
 const Cstress=[(s[2]-s[1])/(2*coarse),(s[4]-s[3])/(2*fine)];
 const limit=x=>(4*x[1]-x[0])/3;
 const a=limit(Cenergy), b=limit(Cstress);
 assert.ok(a>.1&&b>.1&&Math.abs(a-b)<2e-6);
 return {Cenergy,Cstress,richEnergy:a,richStress:b};
}
const modulus=fit(result,x=>x.stress_xy_eV_per_A3);
if(process.argv[2]){
 const z=JSON.parse(readFileSync(process.argv[2],"utf8"));
 assert.equal(z.schema,"lx-ase-cu-shear-result-v1");assert.equal(z.ase,"3.25.0");
 assert.equal(z.model_sha256,createHash("sha256").update(raw).digest("hex"));assert.equal(z.results.length,5);
 for(let i=0;i<5;i++){
   const x=z.results[i],y=result[i];assert.equal(x.strain,y.strain);assert.deepEqual(x.cell,y.cell);
   assert.equal(x.force_eV_per_A.length,3);assert.ok(x.force_eV_per_A.every(v=>Math.abs(v)<1e-10));
   assert.equal(x.stress_eV_per_A3.length,6);assert.ok(Math.abs(x.stress_eV_per_A3[5]-y.stress_xy_eV_per_A3)<1e-8);
   assert.ok(Math.abs(x.energy_eV-y.energy_eV)<1e-10 && Math.abs(x.volume_A3-y.volume_A3)<1e-11);
 }
 const verify=fit(z.results,x=>x.stress_eV_per_A3[5]);
 assert.ok(Math.abs(verify.richStress-modulus.richStress)<1e-6&&Math.abs(verify.richEnergy-modulus.richEnergy)<1e-6);
}
console.log(JSON.stringify({result,modulus,base_isotropic_stress_eV_per_A3:pres}));
