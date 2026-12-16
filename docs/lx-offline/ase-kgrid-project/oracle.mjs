// Exact integer grid and finite Fourier coefficients, independent of ASE.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const raw=readFileSync("model.json"),m=JSON.parse(raw),[A,B,C]=m.milli_A_cell.map(r=>r.map(v=>v/1000));
const [nx,ny,nz]=m.grid,o=m.offset_numerators_over_24.map(v=>v/24);
const scaled=[];
for(let i=0;i<nx;i++)for(let j=0;j<ny;j++)for(let k=0;k<nz;k++)
 scaled.push([(2*i+1-nx)/(2*nx)+o[0],(2*j+1-ny)/(2*ny)+o[1],(2*k+1-nz)/(2*nz)+o[2]]);
// Solve triangular A·k=2πs analytically, not via the guest's pseudoinverse.
const cart=scaled.map(([sx,sy,sz])=>{const x=2*Math.PI*sx/A[0];return [x,(2*Math.PI*sy-B[0]*x)/B[1],2*Math.PI*sz/C[2]];});
// Amplitudes in eighths for ±(1,0), ±(0,1), ±(1,1).
const modes=[[1,0,4],[-1,0,4],[0,1,2],[0,-1,2],[1,1,1],[-1,-1,1]];
const constant=([x,y])=>x%nx===0&&y%ny===0;
assert.ok(modes.every(q=>!constant(q)));
let secondNumerator=0;
for(const [x,y,a] of modes)for(const [u,v,b] of modes){
 if(constant([x+u,y+v])){assert.ok(x+u===0&&y+v===0);secondNumerator+=a*b;}
}
assert.equal(secondNumerator,42);
const second=secondNumerator/64;
const tol=2e-13,dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
if(process.argv[2]){
 const z=JSON.parse(readFileSync(process.argv[2],"utf8"));
 assert.equal(z.schema,"lx-ase-kgrid-result-v1");assert.equal(z.ase,"3.25.0");
 assert.equal(z.model_sha256,createHash("sha256").update(raw).digest("hex"));
 assert.deepEqual(z.grid,m.grid);assert.equal(z.offset.length,3);
 const near=(x,y)=>assert.ok(Number.isFinite(x)&&Math.abs(x-y)<tol,JSON.stringify({x,y}));
 z.offset.forEach((v,j)=>near(v,o[j]));
 assert.equal(z.scaled.length,scaled.length);assert.equal(z.cart_A_inv.length,cart.length);
 for(let i=0;i<scaled.length;i++){
   assert.equal(z.scaled[i].length,3);assert.equal(z.cart_A_inv[i].length,3);
   scaled[i].forEach((v,j)=>{
     near(z.scaled[i][j],v);near(z.cart_A_inv[i][j],cart[i][j]);
     near(dot([A,B,C][j],z.cart_A_inv[i]),2*Math.PI*z.scaled[i][j]);
     near(z.scaled[i][j]+z.scaled[scaled.length-1-i][j],2*o[j]);
   });
 }
 near(z.inverse_max_abs,0);near(z.base_inversion_max_abs,0);
 near(z.toy_mean,0);near(z.toy_second,second);
}
console.log(JSON.stringify({size:[nx,ny,nz],offset:o,scaled,cart,toy_mean:0,toy_second:second}));
