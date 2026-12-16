// Independent two-site FCC EMT lattice sum; no ASE or SciPy imports.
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
const raw=readFileSync("model.json"), m=JSON.parse(raw), a=m.lattice_A, h=a/2;
assert.ok(a>=3.5 && a<=3.8);
const cell=[[0,a,a],[h,0,h],[h,h,0]], volume=a**3/2;
function pairEnergy(positions, c, range) {
  let total=0,gap=Infinity,count=[0,0];
  for(let center=0;center<2;center++){
    let x=0,y=0;
    for(let i=-range;i<=range;i++)for(let j=-range;j<=range;j++)for(let k=-range;k<=range;k++)for(let other=0;other<2;other++){
      if(!(i||j||k)&&other===center) continue;
      const d=c[0].map((_,l)=>positions[other][l]-positions[center][l]+i*c[0][l]+j*c[1][l]+k*c[2][l]);
      const r=Math.hypot(...d); gap=Math.min(gap,Math.abs(r-cut));
      if(r>=cut)continue;
      let [u,v]=moments(r,1);x+=u;y+=v;count[center]++;
    }
    assert.ok(x>0&&y>0);
    const ds=-Math.log(x/norm[0])/(BETA*eta);
    total+=e0*((1+lambda*ds)*Math.exp(-lambda*ds)-1)+6*v0*(Math.exp(-kappa*ds)-y/norm[1]);
  }
  return {total,gap,count};
}
const shear=[[0,0],[1,1],[2,2],[1,2],[0,2],[0,1]];
const E=(r,c)=>pairEnergy(r,c,4).total;
const result=["baseline","displaced"].map((name,i)=>{
  let pos=[[0,0,0],[0,h,h].map((x,j)=>x+(i?m.displacement_A[j]:0))];
  const e=pairEnergy(pos,cell,4), wide=pairEnergy(pos,cell,6);
  assert.deepEqual(e.count,wide.count); assert.ok(e.gap>.002&&Math.abs(e.total-wide.total)<1e-13);
  assert.ok(Math.abs(E(pos.map(v=>v.map((x,j)=>x+[.143,-.27,.21][j])),cell)-e.total)<1e-12);
  const gradient=(fn,step)=>(fn(step)-fn(-step))/(2*step);
  const force=step=>pos.map((_,p)=>[0,1,2].map(l=>-gradient(t=>E(pos.map((v,q)=>v.map((x,k)=>x+(q===p&&k===l?t:0))),cell),step)));
  const stress=step=>shear.map(([l,k])=>{
    const deform=(v,t)=>v.map((x,j)=>x+(j===l?t*v[k]:0)+(l!==k&&j===k?t*v[l]:0));
    return gradient(t=>E(pos.map(v=>deform(v,t)),cell.map(v=>deform(v,t))),step)/(volume*(l===k?1:2));
  });
  const f=force(1e-5), fSmall=force(5e-6), s=stress(1e-5), sSmall=stress(5e-6);
  const force_delta=Math.max(...f.flat().map((x,k)=>Math.abs(x-fSmall.flat()[k])));
  const stress_delta=Math.max(...s.map((x,k)=>Math.abs(x-sSmall[k])));
  assert.ok(force_delta<1e-8&&stress_delta<1e-8);
  assert.ok(f[0].every((x,k)=>Math.abs(x+f[1][k])<1e-8));
  if(i){
    assert.ok(f[0].every(x=>Math.abs(x)>.01));
    assert.ok(s.slice(3).some(x=>Math.abs(x)>.00001));
  }else{
    assert.ok(f.flat().every(x=>Math.abs(x)<1e-8)); assert.ok(s.slice(3).every(x=>Math.abs(x)<1e-8));
  }
  return {case:name,energy_eV:e.total,force_eV_per_A:f,stress_eV_per_A3:s,volume_A3:volume,
    structure:{numbers:[29,29],positions:pos,cell,pbc:[true,true,true]},neighbor_count:e.count,
    cutoff_margin_A:e.gap,force_fd_disagreement:force_delta,stress_fd_disagreement:stress_delta};
});
if(process.argv[2]){
 const got=JSON.parse(readFileSync(process.argv[2],"utf8"));
 assert.equal(got.schema,"lx-ase-cu-emt-displaced-result-v1"); assert.equal(got.ase,"3.25.0");
 assert.equal(got.model_sha256,createHash("sha256").update(raw).digest("hex"));
 assert.equal(got.results.length,result.length);
 for(let i=0;i<result.length;i++){
  const a=got.results[i], b=result[i];
  assert.equal(a.case,b.case); assert.deepEqual(a.structure,b.structure);
  for(const [key,tol] of [["energy_eV",1e-10],["volume_A3",1e-10],["force_eV_per_A",1e-8],["stress_eV_per_A3",1e-8]]){
   let x=[a[key]].flat(Infinity),y=[b[key]].flat(Infinity); assert.equal(x.length,y.length);
   x.forEach((v,j)=>assert.ok(Number.isFinite(v)&&Math.abs(v-y[j])<tol,key));
  }
 }
}
console.log(JSON.stringify(result));
