// Independent integer lattice enumeration, no ASE or NumPy.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const raw=readFileSync("model.json"), m=JSON.parse(raw), c=m.milli_A_cell;
function images(v,p){
  // Every image no longer than the zero-shift image has each component
  // bounded by L1(v); back-substitution gives a conservative finite box.
  const R=v.reduce((r,x)=>r+Math.abs(x),0);
  const b2=p[2]?Math.ceil((R+Math.abs(v[2]))/c[2][2]):0;
  const b1=Math.ceil((R+Math.abs(v[1])+b2*Math.abs(c[2][1]))/c[1][1]);
  const b0=Math.ceil((R+Math.abs(v[0])+b2*Math.abs(c[2][0])+b1*Math.abs(c[1][0]))/c[0][0]);
  let a=[], B=[b0,b1,b2];
  for(let i=-b0;i<=b0;i++)for(let j=-b1;j<=b1;j++)for(let k=-b2;k<=b2;k++){
    const shift=[i,j,k].map(x=>x||0);
    const vec=v.map((u,h)=>u-i*c[0][h]-j*c[1][h]-k*c[2][h]);
    const distance_sq_milli=vec.reduce((s,x)=>s+x*x,0);assert.ok(Number.isSafeInteger(distance_sq_milli));
    a.push({shift,vec,distance_sq_milli});
  }
  a.sort((x,y)=>x.distance_sq_milli-y.distance_sq_milli);
  assert.ok(a[1].distance_sq_milli>a[0].distance_sq_milli);
  return {...a[0],gap_sq_milli:a[1].distance_sq_milli-a[0].distance_sq_milli,bounds:B};
}
const want=m.periodicity.map(p=>({pbc:p,images:m.milli_A_vectors.map(v=>images(v,p))}));
assert.deepEqual(want[0].images.map(x=>x.shift),[[0,1,0],[0,0,1],[2,0,1]]);
assert.deepEqual(want[1].images.map(x=>x.shift),[[0,1,0],[0,0,0],[2,0,0]]);
// First vector's fractional components (.49,.49,0) are unchanged by simple rounding.
assert.deepEqual(want[0].images[0].vec,[22,-510,0]);assert.deepEqual(want[1].images[1].vec,[100,200,4900]);
if(process.argv[2]){
 const x=JSON.parse(readFileSync(process.argv[2],"utf8"));
 assert.equal(x.schema,"lx-ase-mic-result-v1");assert.equal(x.ase,"3.25.0");
 assert.equal(x.model_sha256,createHash("sha256").update(raw).digest("hex"));assert.equal(x.results.length,want.length);
 for(let i=0;i<want.length;i++){
   const a=x.results[i],r=want[i];assert.deepEqual(a.pbc,r.pbc);
   assert.equal(a.vectors_A.length,r.images.length);assert.equal(a.distances_A.length,r.images.length);
   r.images.forEach((y,j)=>{
      assert.equal(a.vectors_A[j].length,3);
      y.vec.forEach((v,k)=>assert.ok(Math.abs(a.vectors_A[j][k]-v/1000)<2e-12));
      assert.ok(Math.abs(a.distances_A[j]-Math.sqrt(y.distance_sq_milli)/1000)<2e-12);
   });
 }
}
console.log(JSON.stringify(want));
