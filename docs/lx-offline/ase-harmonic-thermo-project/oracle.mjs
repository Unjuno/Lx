// Independent finite oscillator state ensembles. No ASE or SciPy imports.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const raw=readFileSync("model.json"),m=JSON.parse(raw),h=m.derivative_step_K;
// Published CODATA 2014 measured k/e values used by this ASE release.
const kb=1.38064852e-23/1.6021766208e-19;
const zpe=m.modes_eV.reduce((a,b)=>a+b/2,0);
function ensemble(T, count){
  let U=m.potential_eV, F=m.potential_eV, S=0, last=0;
  for(let e of m.modes_eV){
   const q=Array.from({length:count},(_,n)=>Math.exp(-n*e/(kb*T)));
   const Z=q.reduce((s,x)=>s+x,0); last=Math.max(last,q.at(-1));
   const probs=q.map(x=>x/Z);
   U+=e/2+probs.reduce((s,x,n)=>s+x*n*e,0);
   F+=e/2-kb*T*Math.log(Z);
   S-=kb*probs.reduce((s,x)=>s+(x>0?x*Math.log(x):0),0);
  }
  return {internal_eV:U,entropy_eV_per_K:S,free_eV:F,last};
}
const want=m.temperatures_K.map(T=>{
 const main=ensemble(T,256), checked=ensemble(T,512);
 assert.ok(main.last<1e-27);
 for(const k of ["internal_eV","entropy_eV_per_K","free_eV"])assert.ok(Math.abs(main[k]-checked[k])<2e-14);
 const lower=ensemble(T-h,256).free_eV,upper=ensemble(T+h,256).free_eV;
 const df=(lower-upper)/(2*h);
 assert.ok(Math.abs(df-main.entropy_eV_per_K)<1e-10);
 assert.ok(Math.abs(main.internal_eV-T*main.entropy_eV_per_K-main.free_eV)<1e-14);
 return {temperature_K:T,internal_eV:main.internal_eV,entropy_eV_per_K:main.entropy_eV_per_K,
         free_eV:main.free_eV,free_lower_eV:lower,free_upper_eV:upper,minus_dF_dT_eV_per_K:df};
});
assert.ok(want[0].internal_eV-m.potential_eV-zpe<.0001);
assert.ok(want.slice(1).every((x,i)=>x.internal_eV>want[i].internal_eV&&x.free_eV<want[i].free_eV&&x.entropy_eV_per_K>want[i].entropy_eV_per_K));
if(process.argv[2]){
 const r=JSON.parse(readFileSync(process.argv[2],"utf8"));
 assert.equal(r.schema,"lx-ase-harmonic-thermo-result-v1");assert.equal(r.ase,"3.25.0");
 assert.equal(r.model_sha256,createHash("sha256").update(raw).digest("hex"));
 assert.ok(Math.abs(r.zpe_eV-zpe)<1e-13);assert.equal(r.results.length,want.length);
 for(let i=0;i<want.length;i++){
   const a=r.results[i],b=want[i];
   assert.equal(a.temperature_K,b.temperature_K);
   for(const k of ["internal_eV","entropy_eV_per_K","free_eV","free_lower_eV","free_upper_eV"])
    assert.ok(Number.isFinite(a[k])&&Math.abs(a[k]-b[k])<1e-12);
   assert.ok(Math.abs((a.free_lower_eV-a.free_upper_eV)/(2*h)-a.entropy_eV_per_K)<1e-10);
   assert.ok(Math.abs(a.internal_eV-a.temperature_K*a.entropy_eV_per_K-a.free_eV)<1e-14);
 }
}
console.log(JSON.stringify({zpe_eV:zpe,kB_eV_per_K:kb,results:want}));
